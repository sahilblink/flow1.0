"""
Shopify Services
Business logic for Shopify integration and webhook processing
"""
import hmac
import hashlib
import json
import base64
from datetime import datetime
from flask import current_app
from app.extensions import db
from app.models import ShopifyIntegration, Contact, ContactList
import uuid

def verify_shopify_webhook(request, webhook_secret):
    """Verify Shopify webhook signature"""
    try:
        # Get the HMAC signature from the header
        signature = request.headers.get('X-Shopify-Hmac-Sha256')
        if not signature:
            return False

        # Get the request body (raw bytes)
        body = request.get_data()
        
        # Calculate the expected signature using base64 encoding (not hex)
        calculated_hmac = base64.b64encode(
            hmac.new(
                webhook_secret.encode('utf-8'),
                body,
                hashlib.sha256
            ).digest()
        ).decode('utf-8')
        
        # Compare signatures using secure comparison
        return hmac.compare_digest(signature, calculated_hmac)
    
    except Exception as e:
        current_app.logger.error(f"❌ Webhook verification error: {str(e)}")
        return False

def process_checkout_update(checkout_data):
    """Process Shopify checkout update webhook"""
    try:
        current_app.logger.info(f"📦 Processing checkout update: {checkout_data.get('id')}")
        
        # Extract customer information
        customer = checkout_data.get('customer', {})
        billing_address = checkout_data.get('billing_address', {})
        
        # Check SMS marketing consent
        sms_consent = customer.get('sms_marketing_consent', {})
        if sms_consent.get('state') != 'subscribed':
            current_app.logger.info("⏭️ Customer not subscribed to SMS marketing - skipping contact storage")
            return True
        
        # Extract contact information
        name = f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip()
        phone = customer.get('phone') or billing_address.get('phone')
        
        if not phone:
            current_app.logger.warning("⚠️ No phone number found in checkout data")
            return True
            
        if not name:
            name = f"Customer {customer.get('id', 'Unknown')}"
        
        # Store contact with SMS opt-in
        user_id = None  # Note: Need to determine how to get user_id from Shopify webhook
        success = store_sms_contact(name, phone, user_id, source="shopify_checkout")
        
        return success
    
    except Exception as e:
        current_app.logger.error(f"❌ Error processing checkout: {str(e)}")
        return False

def get_shopify_integration(user_id):
    """Get Shopify integration for user"""
    try:
        integration = ShopifyIntegration.query.filter_by(user_id=user_id).first()
        return integration
    except Exception as e:
        current_app.logger.error(f"❌ Error getting Shopify integration: {str(e)}")
        return None

def create_shopify_integration(user_id, store_name, access_token, api_key=None, secret_key=None):
    """Create new Shopify integration"""
    try:
        # Check if integration already exists for this user and store
        existing = ShopifyIntegration.query.filter_by(
            user_id=user_id, 
            store_name=store_name
        ).first()
        
        if existing:
            # Update existing integration
            existing.access_token = access_token
            existing.api_key = api_key
            existing.secret_key = secret_key
            existing.updated_at = datetime.utcnow()
            db.session.commit()
            current_app.logger.info(f"✅ Updated Shopify integration for {store_name}")
            return existing
        else:
            # Create new integration
            integration = ShopifyIntegration()
            integration.user_id = user_id
            integration.store_name = store_name
            integration.access_token = access_token
            integration.api_key = api_key
            integration.secret_key = secret_key
            db.session.add(integration)
            db.session.commit()
            
            current_app.logger.info(f"✅ Created new Shopify integration for {store_name}")
            return integration
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error creating Shopify integration: {str(e)}")
        return None

def process_order_webhook(order_data):
    """Process Shopify order creation webhook"""
    try:
        current_app.logger.info(f"📦 Processing order: {order_data.get('id')}")
        
        # Extract customer information
        customer = order_data.get('customer', {})
        if not customer:
            current_app.logger.info("⏭️ No customer data in order - skipping contact processing")
            return True
        
        # Check SMS marketing consent (primary method)
        sms_consent = customer.get('sms_marketing_consent', {})
        has_sms_consent = sms_consent.get('state') == 'subscribed'
        
        # Check note_attributes for SMS opt-in (fallback method)
        has_note_consent = False
        note_attributes = order_data.get('note_attributes', [])
        for attr in note_attributes:
            if 'Subscribe' in attr.get('name', '') and attr.get('value') == 'on':
                has_note_consent = True
                current_app.logger.info(f"📝 Found SMS opt-in via note_attributes: {attr.get('name')}")
                break
        
        # Skip if no consent found via either method
        if not has_sms_consent and not has_note_consent:
            current_app.logger.info("⏭️ Customer not subscribed to SMS marketing via consent or note_attributes - skipping contact storage")
            return True
        
        # Extract contact information
        name = f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip()
        phone = customer.get('phone') or order_data.get('phone')
        
        if not phone:
            # Try billing address phone as fallback
            billing_address = order_data.get('billing_address', {})
            phone = billing_address.get('phone')
        
        if not phone:
            current_app.logger.warning("⚠️ No phone number found in order data")
            return True
            
        if not name:
            name = f"Customer {customer.get('id', 'Unknown')}"
        
        # Store contact with SMS opt-in (determine source based on consent method)
        user_id = None  # Note: Need to determine how to get user_id from Shopify webhook
        source = "shopify_note_attribute" if has_note_consent else "shopify_order"
        success = store_sms_contact(name, phone, user_id, source=source)
        
        return success
    
    except Exception as e:
        current_app.logger.error(f"❌ Error processing order: {str(e)}")
        return False

def get_or_create_shopify_contact_list(user_id):
    """Get or create the 'Shopify Subscribed Contacts' contact list"""
    try:
        from flask import session
        
        # If no user_id provided, try to get from session
        if not user_id:
            user_id = session.get('user_id')
        
        if not user_id:
            current_app.logger.error("❌ No user_id available for contact list creation")
            return None
        
        # Check if the list already exists for this user
        shopify_list = ContactList.query.filter_by(
            name="Shopify Subscribed Contacts",
            user_id=user_id
        ).first()
        
        if shopify_list:
            return shopify_list
        
        # Create the list if it doesn't exist
        new_list = ContactList()
        new_list.id = str(uuid.uuid4())
        new_list.name = "Shopify Subscribed Contacts"
        new_list.user_id = user_id
        
        db.session.add(new_list)
        db.session.commit()
        
        current_app.logger.info(f"✅ Created 'Shopify Subscribed Contacts' contact list for user {user_id}")
        return new_list
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error creating Shopify contact list: {str(e)}")
        return None

def store_sms_contact(name, phone_number, user_id, source="unknown"):
    """Store SMS opt-in contact in database and assign to Shopify contact list"""
    try:
        from flask import session
        
        # If no user_id provided, try to get from session
        if not user_id:
            user_id = session.get('user_id')
        
        # Get or create the Shopify contact list
        shopify_list = get_or_create_shopify_contact_list(user_id)
        if not shopify_list:
            current_app.logger.error("❌ Failed to get/create Shopify contact list")
            return False
        
        # Check if contact already exists (by phone number)
        existing_contact = Contact.query.filter_by(phone_number=phone_number).first()
        
        if existing_contact:
            # Update existing contact if not already SMS opted-in
            if not existing_contact.sms_opt_in:
                existing_contact.sms_opt_in = True
                existing_contact.sms_opt_in_at = datetime.utcnow()
                existing_contact.sms_opt_in_source = source
                # Update name if it was generic and we have a better one
                if existing_contact.name and existing_contact.name.startswith('Customer ') and not name.startswith('Customer '):
                    existing_contact.name = name
            
            # Assign user_id and list_id if not already set
            if not existing_contact.user_id:
                existing_contact.user_id = user_id
            if not existing_contact.list_id:
                existing_contact.list_id = shopify_list.id
                current_app.logger.info(f"✅ Assigned existing contact to Shopify list: {name} ({phone_number})")
            
            db.session.commit()
            current_app.logger.info(f"✅ Updated existing contact: {name} ({phone_number})")
            return True
        
        # Create new contact with SMS opt-in and assign to Shopify list
        new_contact = Contact()
        new_contact.name = name
        new_contact.phone_number = phone_number
        new_contact.user_id = user_id
        new_contact.list_id = shopify_list.id  # Assign to Shopify contact list
        new_contact.sms_opt_in = True
        new_contact.sms_opt_in_at = datetime.utcnow()
        new_contact.sms_opt_in_source = source
        
        db.session.add(new_contact)
        db.session.commit()
        
        current_app.logger.info(f"✅ Stored contact and assigned to Shopify list: {name} ({phone_number})")
        return True
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error storing SMS contact: {str(e)}")
        return False