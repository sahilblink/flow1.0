
#!/usr/bin/env python3
"""
Test script to generate valid Shopify webhook HMAC and test the endpoint
"""

import json
import hmac
import hashlib
import base64
import requests
import os

# Sample checkout data with SMS consent
checkout_data = {
    "id": 450789469,
    "token": "2a1ace52255252df566d0faed6b0d7ca",
    "email": "bob.norman@mail.example.com",
    "sms_marketing_consent": {
        "state": "subscribed",
        "opt_in_level": "single_opt_in",
        "consent_updated_at": "2021-01-01T12:00:00-05:00",
        "consent_collected_from": "CHECKOUT"
    },
    "customer": {
        "id": 207119551,
        "email": "bob.norman@mail.example.com",
        "first_name": "Bob",
        "last_name": "Norman",
        "phone": "+16136120707"
    },
    "billing_address": {
        "first_name": "Bob",
        "last_name": "Norman",
        "phone": "+1(502)-459-2181",
        "address1": "Chestnut Street 92",
        "city": "Louisville",
        "zip": "40202",
        "province": "Kentucky",
        "country": "United States"
    },
    "shipping_address": {
        "first_name": "Bob",
        "last_name": "Norman", 
        "phone": "+1(502)-459-2181",
        "address1": "Chestnut Street 92",
        "city": "Louisville",
        "zip": "40202",
        "province": "Kentucky",
        "country": "United States"
    },
    "created_at": "2012-10-12T07:05:27-04:00",
    "updated_at": "2012-10-12T07:05:27-04:00"
}

def generate_hmac(payload, secret):
    """Generate HMAC signature for Shopify webhook"""
    if isinstance(payload, dict):
        payload = json.dumps(payload, separators=(',', ':'))
    
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    
    digest = hmac.new(
        secret.encode('utf-8'),
        payload,
        digestmod=hashlib.sha256
    ).digest()
    
    return base64.b64encode(digest).decode('utf-8')

def test_webhook_endpoint():
    """Test the Shopify webhook endpoint"""
    # Get webhook secret from environment
    webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
    if not webhook_secret:
        print("❌ SHOPIFY_WEBHOOK_SECRET environment variable not set")
        return False
    
    # Convert payload to JSON string (exactly as Shopify sends it)
    json_payload = json.dumps(checkout_data, separators=(',', ':'))
    
    # Generate HMAC
    hmac_signature = generate_hmac(json_payload, webhook_secret)
    
    print("🔧 Testing Shopify Webhook")
    print("=" * 50)
    print(f"Webhook Secret: {webhook_secret[:10]}...")
    print(f"Generated HMAC: {hmac_signature}")
    print(f"Payload size: {len(json_payload)} bytes")
    print()
    
    # Test the endpoint
    url = "http://0.0.0.0:5000/shopify/webhook/checkout/update"
    headers = {
        'Content-Type': 'application/json',
        'X-Shopify-Hmac-Sha256': hmac_signature,
        'X-Shopify-Shop-Domain': 'test-shop.myshopify.com',
        'X-Shopify-Topic': 'checkouts/update',
        'User-Agent': 'Shopify/Test'
    }
    
    try:
        response = requests.post(url, data=json_payload, headers=headers, timeout=30)
        
        print(f"Response Status: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            print("✅ Webhook test successful!")
            print()
            return True
        else:
            print("❌ Webhook test failed!")
            print()
            return False
            
    except Exception as e:
        print(f"❌ Error testing webhook: {str(e)}")
        print()
        return False

def generate_curl_command():
    """Generate a curl command for testing"""
    webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET', 'your-webhook-secret-here')
    
    # Convert payload to JSON string
    json_payload = json.dumps(checkout_data, separators=(',', ':'))
    
    # Generate HMAC
    hmac_signature = generate_hmac(json_payload, webhook_secret)
    
    print("📋 cURL Command for Testing:")
    print("=" * 50)
    
    curl_command = f'''curl -X POST http://0.0.0.0:5000/shopify/webhook/checkout/update \\
  -H "Content-Type: application/json" \\
  -H "X-Shopify-Hmac-Sha256: {hmac_signature}" \\
  -H "X-Shopify-Shop-Domain: test-shop.myshopify.com" \\
  -H "X-Shopify-Topic: checkouts/update" \\
  -H "User-Agent: Shopify/Test" \\
  -d '{json_payload}\'
'''
    
    print(curl_command)
    print()
    print(f"🔑 HMAC Signature: {hmac_signature}")
    print(f"📦 Payload: {json_payload}")

if __name__ == '__main__':
    print("🚀 Shopify Webhook Testing Tool")
    print("=" * 50)
    
    # Generate curl command
    generate_curl_command()
    
    print()
    
    # Test the endpoint if Flask app is running
    success = test_webhook_endpoint()
    
    # Exit with appropriate code
    exit(0 if success else 1)
