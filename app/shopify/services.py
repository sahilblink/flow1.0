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
from app.models import ShopifyIntegration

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
        
        # Process SMS consent if available
        phone = billing_address.get('phone') or customer.get('phone')
        if phone:
            current_app.logger.info(f"📱 Phone number found: {phone}")
            # In production, this would add to contact list or process consent
        
        return True
    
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
            integration = ShopifyIntegration(
                user_id=user_id,
                store_name=store_name,
                access_token=access_token,
                api_key=api_key,
                secret_key=secret_key
            )
            db.session.add(integration)
            db.session.commit()
            
            current_app.logger.info(f"✅ Created new Shopify integration for {store_name}")
            return integration
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error creating Shopify integration: {str(e)}")
        return None