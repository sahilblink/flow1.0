
#!/usr/bin/env python3
"""
Script to set up Shopify webhooks for SMS consent collection.
Run this after configuring your Shopify app credentials.
"""

import os
import requests
import json
from urllib.parse import urljoin

def setup_shopify_webhooks(user_id=None, shopify_integration_id=None):
    """Set up all required Shopify webhooks for SMS consent"""
    
    # Import database models
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models import db, ShopifyIntegration, UserDetails
    from app import app
    
    with app.app_context():
        # Get Shopify integration from database
        if shopify_integration_id:
            shopify_integration = db.session.query(ShopifyIntegration).filter_by(
                id=shopify_integration_id
            ).first()
        elif user_id:
            shopify_integration = db.session.query(ShopifyIntegration).filter_by(
                user_id=user_id
            ).first()
        else:
            # Get first available integration
            shopify_integration = db.session.query(ShopifyIntegration).first()
        
        if not shopify_integration:
            print("❌ No Shopify integration found in database")
            print("   Please add your Shopify credentials to the database first")
            return False
        
        # Extract credentials from database
        shop_domain = shopify_integration.hostname
        api_key = shopify_integration.api_key
        api_secret = shopify_integration.secret_key
        access_token = shopify_integration.access_token
        
        # Get webhook secret from environment (still needed for HMAC)
        webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
        app_base_url = os.environ.get('REPL_URL') or os.environ.get('APP_BASE_URL')
        
        if not all([shop_domain, api_key, api_secret, access_token, webhook_secret, app_base_url]):
            print("❌ Missing required configuration:")
            print(f"   Shop Domain: {'✓' if shop_domain else '❌'}")
            print(f"   API Key: {'✓' if api_key else '❌'}")
            print(f"   API Secret: {'✓' if api_secret else '❌'}")
            print(f"   Access Token: {'✓' if access_token else '❌'}")
            print(f"   Webhook Secret: {'✓' if webhook_secret else '❌'}")
            print(f"   App Base URL: {'✓' if app_base_url else '❌'}")
            return False
    
    # Define webhooks to create
    webhooks_to_create = [
        {
            'topic': 'checkouts/create',
            'address': urljoin(app_base_url, '/shopify/webhook/checkout/create'),
            'description': 'Captures SMS consent when checkout is created'
        },
        {
            'topic': 'checkouts/update',
            'address': urljoin(app_base_url, '/shopify/webhook/checkout/update'),
            'description': 'Captures SMS consent when checkout is updated'
        },
        {
            'topic': 'orders/paid',
            'address': urljoin(app_base_url, '/shopify/webhook/order/paid'),
            'description': 'Legacy webhook for paid orders (backup)'
        }
    ]
    
    print(f"🔧 Setting up Shopify webhooks...")
    print(f"   Shop: {shop_domain}")
    
    # Prepare API request base using access token
    api_url_base = f"https://{shop_domain}/admin/api/2023-10"
    auth_headers = {
        'X-Shopify-Access-Token': access_token,
        'Content-Type': 'application/json'
    }
    
    created_webhooks = []
    
    for webhook_config in webhooks_to_create:
        topic = webhook_config['topic']
        address = webhook_config['address']
        description = webhook_config['description']
        
        print(f"\n📌 Creating webhook: {topic}")
        print(f"   URL: {address}")
        print(f"   Purpose: {description}")
        
        webhook_data = {
            "webhook": {
                "topic": topic,
                "address": address,
                "format": "json"
            }
        }
        
        try:
            response = requests.post(
                f"{api_url_base}/webhooks.json",
                json=webhook_data,
                headers=auth_headers,
                timeout=30
            )
            
            if response.status_code == 201:
                webhook_info = response.json()
                webhook_id = webhook_info['webhook']['id']
                print(f"   ✅ Created successfully (ID: {webhook_id})")
                created_webhooks.append({
                    'topic': topic,
                    'id': webhook_id,
                    'address': address
                })
            elif response.status_code == 422:
                # Check if webhook already exists
                error_data = response.json()
                if 'address' in str(error_data.get('errors', {})):
                    print(f"   ⚠️  Webhook already exists for {topic}")
                else:
                    print(f"   ❌ Validation error: {error_data}")
            else:
                print(f"   ❌ Failed: {response.status_code} - {response.text}")
        
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Network error: {str(e)}")
        except Exception as e:
            print(f"   ❌ Unexpected error: {str(e)}")
    
    return len(created_webhooks) > 0

def list_existing_webhooks(user_id=None):
    """List existing webhooks for debugging"""
    # Import database models
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models import db, ShopifyIntegration
    from app import app
    
    with app.app_context():
        # Get Shopify integration from database
        if user_id:
            shopify_integration = db.session.query(ShopifyIntegration).filter_by(
                user_id=user_id
            ).first()
        else:
            shopify_integration = db.session.query(ShopifyIntegration).first()
        
        if not shopify_integration:
            print("❌ No Shopify integration found in database")
            return
        
        shop_domain = shopify_integration.hostname
        access_token = shopify_integration.access_token
    
    api_url = f"https://{shop_domain}/admin/api/2023-10/webhooks.json"
    headers = {
        'X-Shopify-Access-Token': access_token,
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(api_url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            webhooks = response.json().get('webhooks', [])
            print(f"📋 Found {len(webhooks)} existing webhooks:")
            for webhook in webhooks:
                print(f"   ID: {webhook['id']}")
                print(f"   Topic: {webhook['topic']}")
                print(f"   URL: {webhook['address']}")
                print(f"   Created: {webhook.get('created_at', 'Unknown')}")
                print()
        else:
            print(f"❌ Failed to list webhooks: {response.status_code}")
            print(f"   Response: {response.text}")
    
    except Exception as e:
        print(f"❌ Error listing webhooks: {str(e)}")

def delete_webhook(webhook_id, user_id=None):
    """Delete a specific webhook by ID"""
    # Import database models
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models import db, ShopifyIntegration
    from app import app
    
    with app.app_context():
        # Get Shopify integration from database
        if user_id:
            shopify_integration = db.session.query(ShopifyIntegration).filter_by(
                user_id=user_id
            ).first()
        else:
            shopify_integration = db.session.query(ShopifyIntegration).first()
        
        if not shopify_integration:
            print("❌ No Shopify integration found in database")
            return False
        
        shop_domain = shopify_integration.hostname
        access_token = shopify_integration.access_token
    
    api_url = f"https://{shop_domain}/admin/api/2023-10/webhooks/{webhook_id}.json"
    headers = {
        'X-Shopify-Access-Token': access_token,
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.delete(api_url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            print(f"✅ Webhook {webhook_id} deleted successfully")
            return True
        else:
            print(f"❌ Failed to delete webhook {webhook_id}: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    
    except Exception as e:
        print(f"❌ Error deleting webhook {webhook_id}: {str(e)}")
        return False

if __name__ == '__main__':
    import sys
    
    print("🚀 Shopify SMS Consent Webhook Setup")
    print("=" * 50)
    
    # Get user ID from command line argument if provided
    user_id = None
    if len(sys.argv) > 1:
        user_id = sys.argv[1]
        print(f"Using user ID: {user_id}")
    
    # List existing webhooks first
    print("\n1. Checking existing webhooks...")
    list_existing_webhooks(user_id)
    
    # Set up new webhooks
    print("\n2. Setting up SMS consent webhooks...")
    success = setup_shopify_webhooks(user_id)
    
    if success:
        print("\n✅ Setup complete! Your Shopify store will now capture SMS consent")
        print("   from checkout events and send them to your Flask app.")
        print("\n📝 Webhook endpoints created:")
        print("   • /shopify/webhook/checkout/create - Captures consent during checkout")
        print("   • /shopify/webhook/checkout/update - Captures consent updates")
        print("   • /shopify/webhook/order/paid - Legacy backup for paid orders")
        print("\n🧪 Testing recommendations:")
        print("   1. Go to your Shopify store checkout page")
        print("   2. Enter phone number and check SMS consent checkbox")
        print("   3. Complete or abandon checkout")
        print("   4. Check your app logs to see webhook events being processed")
        print("   5. Verify SMS consent records are created in your database")
    else:
        print("\n❌ Setup incomplete. Please check your configuration and try again.")
        
    print("\n🔧 Management commands:")
    print("   • To list webhooks: python setup_shopify_webhooks.py list")
    print("   • To delete webhook: python setup_shopify_webhooks.py delete <webhook_id>")
