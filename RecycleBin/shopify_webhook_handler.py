import os
import json
import requests
import hmac
import hashlib
import time
from datetime import datetime
from flask import Flask, request, jsonify
import logging
import base64 # Import base64 as requested

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ShopifyWebhookHandler:
    def __init__(self, webhook_secret, flask_api_base_url):
        self.webhook_secret = webhook_secret
        self.flask_api_base_url = flask_api_base_url.rstrip('/')
        self.max_retries = 3
        self.retry_delay = 2  # seconds

    def get_shopify_integration_by_domain(self, shop_domain):
        """Get Shopify integration from database by shop domain"""
        try:
            # Import here to avoid circular imports
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            from models import db, ShopifyIntegration
            from app import app
            
            with app.app_context():
                # Find integration by hostname
                integration = db.session.query(ShopifyIntegration).filter_by(
                    hostname=shop_domain
                ).first()
                
                if integration:
                    logger.info(f"✅ Found Shopify integration for domain: {shop_domain}")
                    return {
                        'id': integration.id,
                        'user_id': integration.user_id,
                        'hostname': integration.hostname,
                        'api_key': integration.api_key,
                        'secret_key': integration.secret_key,
                        'access_token': integration.access_token
                    }
                else:
                    logger.warning(f"⚠️ No Shopify integration found for domain: {shop_domain}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Error getting Shopify integration: {str(e)}")
            return None

    def verify_webhook(self, data, hmac_header, shop_domain=None):
        """Verify the webhook signature from Shopify"""
        if not hmac_header:
            return False

        try:
            # If shop domain is provided, try to get the specific webhook secret
            webhook_secret = self.webhook_secret
            
            if shop_domain:
                integration = self.get_shopify_integration_by_domain(shop_domain)
                if integration:
                    # Use shop-specific webhook secret if available
                    # For now, we'll use the global webhook secret but this can be extended
                    logger.info(f"Using webhook secret for shop: {shop_domain}")
            
            digest = hmac.new(
                webhook_secret.encode('utf-8'),
                data,
                digestmod=hashlib.sha256
            ).digest()
            computed_hmac = base64.b64encode(digest)

            return hmac.compare_digest(computed_hmac, hmac_header.encode('utf-8'))
        except Exception as e:
            logger.error(f"Error verifying webhook: {str(e)}")
            return False

    def extract_customer_data(self, order_data):
        """Extract customer name and phone from Shopify order"""
        try:
            # Get customer info from order
            customer = order_data.get('customer', {})
            billing_address = order_data.get('billing_address', {})
            shipping_address = order_data.get('shipping_address', {})

            # Extract name - prioritize customer first_name/last_name, then addresses
            first_name = (customer.get('first_name') or 
                         billing_address.get('first_name') or 
                         shipping_address.get('first_name', ''))

            last_name = (customer.get('last_name') or 
                        billing_address.get('last_name') or 
                        shipping_address.get('last_name', ''))

            name = f"{first_name} {last_name}".strip()
            if not name:
                name = customer.get('email', '').split('@')[0]  # Fallback to email username

            # Extract phone - prioritize customer phone, then addresses
            phone = (customer.get('phone') or 
                    billing_address.get('phone') or 
                    shipping_address.get('phone'))

            # Clean phone number for India
            if phone:
                # Remove all non-digit characters
                digits_only = ''.join(filter(str.isdigit, phone))
                if digits_only:
                    # Handle Indian phone numbers
                    if len(digits_only) == 10:
                        # Indian mobile number without country code
                        phone = f"+91{digits_only}"
                    elif len(digits_only) == 12 and digits_only.startswith('91'):
                        # Indian number with country code (919876543210)
                        phone = f"+{digits_only}"
                    elif len(digits_only) > 10:
                        # Take last 10 digits and add +91 (fallback)
                        phone = f"+91{digits_only[-10:]}"
                    else:
                        # Invalid format, keep original
                        phone = digits_only
            
            return {
                'name': name,
                'phone_number': phone,
                'email': customer.get('email'),
                'order_id': order_data.get('id'),
                'order_number': order_data.get('order_number')
            }

        except Exception as e:
            logger.error(f"Error extracting customer data: {str(e)}")
            return None

    def send_sms_consent(self, customer_data, retry_count=0):
        """Send SMS consent data to Flask API with retry logic"""
        try:
            if not customer_data.get('phone_number') or not customer_data.get('name'):
                logger.warning(f"Missing required data for order {customer_data.get('order_id')}: name={customer_data.get('name')}, phone={customer_data.get('phone_number')}")
                return False

            # Prepare payload for Flask API
            payload = {
                'name': customer_data['name'],
                'phone_number': customer_data['phone_number'],
                'source': f"shopify_checkout_{customer_data.get('order_number', 'unknown')}"
            }

            # Add optional metadata
            if customer_data.get('email'):
                payload['email'] = customer_data['email']
            if customer_data.get('order_id'):
                payload['order_id'] = customer_data['order_id']

            # Make request to Flask API
            response = requests.post(
                f"{self.flask_api_base_url}/api/consent/sms",
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'User-Agent': 'ShopifyWebhook/1.0'
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                logger.info(f"SMS consent collected successfully for order {customer_data.get('order_id')}: {result.get('message')}")
                return True
            else:
                logger.error(f"Flask API error ({response.status_code}): {response.text}")

                # Retry on 5xx errors or timeouts
                if response.status_code >= 500 and retry_count < self.max_retries:
                    time.sleep(self.retry_delay * (retry_count + 1))
                    return self.send_sms_consent(customer_data, retry_count + 1)

                return False

        except requests.exceptions.Timeout:
            logger.error(f"Timeout sending SMS consent for order {customer_data.get('order_id')}")
            if retry_count < self.max_retries:
                time.sleep(self.retry_delay * (retry_count + 1))
                return self.send_sms_consent(customer_data, retry_count + 1)
            return False

        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error sending SMS consent for order {customer_data.get('order_id')}")
            if retry_count < self.max_retries:
                time.sleep(self.retry_delay * (retry_count + 1))
                return self.send_sms_consent(customer_data, retry_count + 1)
            return False

        except Exception as e:
            logger.error(f"Unexpected error sending SMS consent: {str(e)}")
            return False

    def extract_checkout_data(self, checkout_data):
        """Extract customer name and phone from Shopify checkout"""
        try:
            # Get customer info from checkout
            customer = checkout_data.get('customer', {})
            billing_address = checkout_data.get('billing_address', {})
            shipping_address = checkout_data.get('shipping_address', {})

            # Check for SMS marketing consent
            sms_marketing_consent = checkout_data.get('sms_marketing_consent')
            if not sms_marketing_consent or sms_marketing_consent.get('state') != 'subscribed':
                logger.info(f"Checkout {checkout_data.get('id')} - SMS consent not given or not subscribed")
                return None

            # Extract name - prioritize customer first_name/last_name, then addresses
            first_name = (customer.get('first_name') or 
                         billing_address.get('first_name') or 
                         shipping_address.get('first_name', ''))

            last_name = (customer.get('last_name') or 
                        billing_address.get('last_name') or 
                        shipping_address.get('last_name', ''))

            name = f"{first_name} {last_name}".strip()
            if not name:
                name = customer.get('email', '').split('@')[0] if customer.get('email') else 'Unknown'

            # Extract phone - prioritize customer phone, then addresses
            phone = (customer.get('phone') or 
                    billing_address.get('phone') or 
                    shipping_address.get('phone'))

            # Clean phone number for India
            if phone:
                # Remove all non-digit characters
                digits_only = ''.join(filter(str.isdigit, phone))
                if digits_only:
                    # Handle Indian phone numbers
                    if len(digits_only) == 10:
                        # Indian mobile number without country code
                        phone = f"+91{digits_only}"
                    elif len(digits_only) == 12 and digits_only.startswith('91'):
                        # Indian number with country code (919876543210)
                        phone = f"+{digits_only}"
                    elif len(digits_only) > 10:
                        # Take last 10 digits and add +91 (fallback)
                        phone = f"+91{digits_only[-10:]}"
                    else:
                        # Invalid format, keep original
                        phone = digits_only
            
            return {
                'name': name,
                'phone_number': phone,
                'email': customer.get('email'),
                'checkout_id': checkout_data.get('id'),
                'checkout_token': checkout_data.get('token'),
                'consent_timestamp': sms_marketing_consent.get('consent_updated_at')
            }

        except Exception as e:
            logger.error(f"Error extracting checkout data: {str(e)}")
            return None

    def send_checkout_sms_consent(self, customer_data, retry_count=0):
        """Send SMS consent data from checkout to Flask API with retry logic"""
        try:
            # Phone number is required - skip if missing
            if not customer_data.get('phone_number'):
                logger.warning(f"Missing phone number for checkout {customer_data.get('checkout_id')} - skipping SMS consent")
                return False

            # Name defaults to 'Unknown' if not provided
            name = customer_data.get('name') or 'Unknown'

            # Prepare payload for Flask API
            payload = {
                'name': name,
                'phone_number': customer_data['phone_number'],
                'source': f"shopify_checkout_{customer_data.get('checkout_token', 'unknown')}"
            }

            # Add optional metadata
            if customer_data.get('email'):
                payload['email'] = customer_data['email']
            if customer_data.get('checkout_id'):
                payload['checkout_id'] = customer_data['checkout_id']
            if customer_data.get('consent_timestamp'):
                payload['consent_timestamp'] = customer_data['consent_timestamp']

            # Make request to Flask API
            response = requests.post(
                f"{self.flask_api_base_url}/api/consent/sms",
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'User-Agent': 'ShopifyWebhook/1.0'
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                logger.info(f"SMS consent collected successfully for checkout {customer_data.get('checkout_id')}: {result.get('message')}")
                return True
            else:
                logger.error(f"Flask API error ({response.status_code}): {response.text}")

                # Retry on 5xx errors or timeouts
                if response.status_code >= 500 and retry_count < self.max_retries:
                    time.sleep(self.retry_delay * (retry_count + 1))
                    return self.send_checkout_sms_consent(customer_data, retry_count + 1)

                return False

        except requests.exceptions.Timeout:
            logger.error(f"Timeout sending SMS consent for checkout {customer_data.get('checkout_id')}")
            if retry_count < self.max_retries:
                time.sleep(self.retry_delay * (retry_count + 1))
                return self.send_checkout_sms_consent(customer_data, retry_count + 1)
            return False

        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error sending SMS consent for checkout {customer_data.get('checkout_id')}")
            if retry_count < self.max_retries:
                time.sleep(self.retry_delay * (retry_count + 1))
                return self.send_checkout_sms_consent(customer_data, retry_count + 1)
            return False

        except Exception as e:
            logger.error(f"Unexpected error sending SMS consent: {str(e)}")
            return False

    def process_checkout_create(self, checkout_data):
        """Process checkouts/create webhook"""
        try:
            customer_data = self.extract_checkout_data(checkout_data)
            if not customer_data:
                logger.info(f"Checkout {checkout_data.get('id')} - No SMS consent data to process")
                return True  # Not an error, just no consent given

            logger.info(f"Processing checkout/create {customer_data.get('checkout_id')} for customer: {customer_data.get('name')}")

            return self.send_checkout_sms_consent(customer_data)

        except Exception as e:
            logger.error(f"Error processing checkout/create webhook: {str(e)}")
            return False

    def process_checkout_update(self, checkout_data):
        """Process checkouts/update webhook"""
        try:
            customer_data = self.extract_checkout_data(checkout_data)
            if not customer_data:
                logger.info(f"Checkout {checkout_data.get('id')} - No SMS consent data to process")
                return True  # Not an error, just no consent given

            logger.info(f"Processing checkout/update {customer_data.get('checkout_id')} for customer: {customer_data.get('name')}")

            return self.send_checkout_sms_consent(customer_data)

        except Exception as e:
            logger.error(f"Error processing checkout/update webhook: {str(e)}")
            return False

    def process_order_paid(self, order_data):
        """Process order/paid webhook"""
        try:
            customer_data = self.extract_customer_data(order_data)
            if not customer_data:
                return False

            logger.info(f"Processing order {customer_data.get('order_id')} for customer: {customer_data.get('name')}")

            return self.send_sms_consent(customer_data)

        except Exception as e:
            logger.error(f"Error processing order/paid webhook: {str(e)}")
            return False

    def process_consent_sms(self, consent_data):
        """Process the /api/consent/sms endpoint and save to database"""
        try:
            name = consent_data.get('name')
            phone_number = consent_data.get('phone_number')
            email = consent_data.get('email')
            checkout_id = consent_data.get('checkout_id')
            source = consent_data.get('source', 'shopify_checkout')

            if not phone_number or not name:
                logger.warning(f"Missing name or phone number in consent data: {consent_data}")
                return jsonify({'message': 'Name and phone number are required'}), 400

            # Clean phone number for India
            if phone_number:
                digits_only = ''.join(filter(str.isdigit, phone_number))
                if digits_only:
                    if len(digits_only) == 10:
                        phone_number = f"91{digits_only}"
                    elif len(digits_only) == 12 and digits_only.startswith('91'):
                        phone_number = digits_only
                    elif len(digits_only) > 10:
                        phone_number = f"91{digits_only[-10:]}"
                    else:
                        phone_number = digits_only

            # Import database models
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            from models import db, Contact, ContactList, UserDetails
            from app import app
            import uuid

            with app.app_context():
                # Check if contact already exists
                existing_contact = db.session.query(Contact).filter_by(
                    phone_number=phone_number
                ).first()

                if existing_contact:
                    # Update existing contact's SMS opt-in status
                    existing_contact.sms_opt_in = True
                    existing_contact.sms_opt_in_at = datetime.utcnow()
                    existing_contact.sms_opt_in_source = source
                    
                    # Update attributes if provided
                    if email or checkout_id:
                        if not existing_contact.attributes:
                            existing_contact.attributes = {}
                        if email:
                            existing_contact.attributes['email'] = email
                        if checkout_id:
                            existing_contact.attributes['checkout_id'] = checkout_id

                    db.session.commit()
                    logger.info(f"Updated existing contact {existing_contact.name} ({phone_number}) with SMS consent")
                    
                    return jsonify({
                        'success': True,
                        'action': 'updated',
                        'contact_id': str(existing_contact.id),
                        'message': f'Updated existing contact {existing_contact.name} ({phone_number}) with SMS consent'
                    }), 200

                # Get or create default contact list
                default_list = db.session.query(ContactList).filter_by(
                    name='Shopify SMS Subscribers'
                ).first()

                if not default_list:
                    # Create default list - need a user_id, get first available user
                    first_user = db.session.query(UserDetails).first()
                    if not first_user:
                        logger.error("No users found in database - cannot create contact list")
                        return jsonify({'error': 'No users found - please create a user account first'}), 500

                    default_list = ContactList(
                        id=uuid.uuid4(),
                        name='Shopify SMS Subscribers',
                        user_id=first_user.id
                    )
                    db.session.add(default_list)
                    db.session.commit()
                    logger.info(f"Created default contact list: Shopify SMS Subscribers")

                # Create new contact
                new_contact = Contact(
                    id=uuid.uuid4(),
                    name=name,
                    phone_number=phone_number,
                    list_id=default_list.id,
                    user_id=default_list.user_id,
                    sms_opt_in=True,
                    sms_opt_in_at=datetime.utcnow(),
                    sms_opt_in_source=source,
                    attributes={
                        'email': email,
                        'checkout_id': checkout_id
                    } if email or checkout_id else None
                )

                db.session.add(new_contact)
                db.session.commit()
                
                logger.info(f"Created new contact {name} ({phone_number}) with SMS consent")

                return jsonify({
                    'success': True,
                    'action': 'created',
                    'contact_id': str(new_contact.id),
                    'message': f'Created new contact {name} ({phone_number}) with SMS consent'
                }), 200

        except Exception as e:
            logger.error(f"Error processing SMS consent: {str(e)}")
            return jsonify({'error': f'Internal server error processing consent: {str(e)}'}), 500


# Flask app for webhook endpoint
def create_webhook_app():
    app = Flask(__name__)

    # Configuration from environment variables
    SHOPIFY_WEBHOOK_SECRET = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
    FLASK_API_BASE_URL = os.environ.get('FLASK_API_BASE_URL', 'http://0.0.0.0:5000')

    # Log warnings if environment variables are missing
    if not SHOPIFY_WEBHOOK_SECRET:
        logger.warning("SHOPIFY_WEBHOOK_SECRET environment variable is not set.")
    if not FLASK_API_BASE_URL:
        logger.warning("FLASK_API_BASE_URL environment variable is not set. Using default: http://0.0.0.0:5000")

    webhook_handler = ShopifyWebhookHandler(SHOPIFY_WEBHOOK_SECRET, FLASK_API_BASE_URL)

    @app.route('/shopify/webhook/checkout/create', methods=['POST'])
    def handle_checkout_create():
        """Handle Shopify checkouts/create webhook"""
        try:
            # Get raw data and HMAC header
            raw_data = request.get_data()
            hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')

            # Verify webhook authenticity
            if not webhook_handler.verify_webhook(raw_data, hmac_header):
                logger.warning("Invalid webhook signature for checkout/create")
                return jsonify({'error': 'Invalid signature'}), 401

            # Parse JSON data
            try:
                checkout_data = json.loads(raw_data)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in checkout/create webhook payload")
                return jsonify({'error': 'Invalid JSON'}), 400

            # Process the checkout
            success = webhook_handler.process_checkout_create(checkout_data)

            if success:
                return jsonify({'status': 'success', 'message': 'Checkout SMS consent processed'}), 200
            else:
                return jsonify({'status': 'error', 'message': 'Failed to process checkout SMS consent'}), 500

        except Exception as e:
            logger.error(f"Unexpected error in checkout/create webhook handler: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500

    @app.route('/shopify/webhook/checkout/update', methods=['POST'])
    def handle_checkout_update():
        """Handle Shopify checkouts/update webhook"""
        try:
            # Get raw data and HMAC header
            raw_data = request.get_data()
            hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')

            # Verify webhook authenticity
            if not webhook_handler.verify_webhook(raw_data, hmac_header):
                logger.warning("Invalid webhook signature for checkout/update")
                return jsonify({'error': 'Invalid signature'}), 401

            # Parse JSON data
            try:
                checkout_data = json.loads(raw_data)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in checkout/update webhook payload")
                return jsonify({'error': 'Invalid JSON'}), 400

            # Process the checkout
            success = webhook_handler.process_checkout_update(checkout_data)

            if success:
                return jsonify({'status': 'success', 'message': 'Checkout update SMS consent processed'}), 200
            else:
                return jsonify({'status': 'error', 'message': 'Failed to process checkout update SMS consent'}), 500

        except Exception as e:
            logger.error(f"Unexpected error in checkout/update webhook handler: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500

    @app.route('/shopify/webhook/order/paid', methods=['POST'])
    def handle_order_paid():
        """Handle Shopify order/paid webhook"""
        try:
            # Get raw data and HMAC header
            raw_data = request.get_data()
            hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')

            # Verify webhook authenticity
            if not webhook_handler.verify_webhook(raw_data, hmac_header):
                logger.warning("Invalid webhook signature")
                return jsonify({'error': 'Invalid signature'}), 401

            # Parse JSON data
            try:
                order_data = json.loads(raw_data)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in webhook payload")
                return jsonify({'error': 'Invalid JSON'}), 400

            # Process the order
            success = webhook_handler.process_order_paid(order_data)

            if success:
                return jsonify({'status': 'success', 'message': 'SMS consent processed'}), 200
            else:
                return jsonify({'status': 'error', 'message': 'Failed to process SMS consent'}), 500

        except Exception as e:
            logger.error(f"Unexpected error in webhook handler: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500

    @app.route('/api/consent/sms', methods=['POST'])
    def handle_consent_sms():
        """Handle SMS consent from Shopify checkout"""
        try:
            # Get raw data
            raw_data = request.get_data()
            
            # Parse JSON data
            try:
                consent_data = json.loads(raw_data)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in /api/consent/sms payload")
                return jsonify({'error': 'Invalid JSON'}), 400
            
            return webhook_handler.process_consent_sms(consent_data)

        except Exception as e:
            logger.error(f"Unexpected error in /api/consent/sms handler: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500

    @app.route('/shopify/webhook/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()}), 200

    return app

if __name__ == '__main__':
    webhook_app = create_webhook_app()
    webhook_app.run(host='0.0.0.0', port=5001, debug=False)