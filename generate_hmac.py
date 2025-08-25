
#!/usr/bin/env python3
import json
import hmac
import hashlib
import base64
import os

# Your test payload
payload = {
    "id": 450789469,
    "token": "test-token-123",
    "sms_marketing_consent": {
        "state": "subscribed",
        "opt_in_level": "single_opt_in",
        "consent_updated_at": "2021-01-01T12:00:00-05:00"
    },
    "customer": {
        "first_name": "Bob",
        "last_name": "Norman",
        "phone": "+16136120707"
    }
}

# Get your webhook secret
webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET', 'your-webhook-secret-here')

# Convert to JSON string (no spaces)
json_payload = json.dumps(payload, separators=(',', ':'))

# Generate HMAC
digest = hmac.new(
    webhook_secret.encode('utf-8'),
    json_payload.encode('utf-8'),
    digestmod=hashlib.sha256
).digest()

hmac_signature = base64.b64encode(digest).decode('utf-8')

print("JSON Payload:")
print(json_payload)
print()
print("HMAC Signature:")
print(hmac_signature)
print()
print("cURL Command:")
print(f'''curl -X POST http://0.0.0.0:5000/shopify/webhook/checkout/update \\
  -H "Content-Type: application/json" \\
  -H "X-Shopify-Hmac-Sha256: {hmac_signature}" \\
  -d '{json_payload}\'
''')
