
#!/usr/bin/env python3
import json
import hmac
import hashlib
import base64
import os
import requests

# Payload without SMS consent - should be ignored
payload_no_consent = {
    "id": 450789470,
    "token": "no-consent-token",
    "customer": {
        "first_name": "Alice",
        "last_name": "Smith",
        "phone": "+16136120708"
    }
    # No sms_marketing_consent field
}

webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET', 'your-webhook-secret-here')
json_payload = json.dumps(payload_no_consent, separators=(',', ':'))

digest = hmac.new(
    webhook_secret.encode('utf-8'),
    json_payload.encode('utf-8'),
    digestmod=hashlib.sha256
).digest()

hmac_signature = base64.b64encode(digest).decode('utf-8')

print("Testing payload WITHOUT SMS consent (should be ignored):")
print(f"HMAC: {hmac_signature}")

# Test the endpoint
url = "http://0.0.0.0:5000/shopify/webhook/checkout/update"
headers = {
    'Content-Type': 'application/json',
    'X-Shopify-Hmac-Sha256': hmac_signature
}

try:
    response = requests.post(url, data=json_payload, headers=headers)
    print(f"Response: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Error: {e}")
