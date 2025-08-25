
import requests
import json

# Test webhook endpoint
webhook_url = "https://your-replit-url.replit.dev/webhook"

# Test GET request (webhook verification)
print("Testing webhook verification...")
response = requests.get(webhook_url, params={
    'hub.mode': 'subscribe',
    'hub.verify_token': 'your_verify_token',
    'hub.challenge': 'test_challenge'
})
print(f"GET Response: {response.status_code} - {response.text}")

# Test POST request (message simulation)
print("\nTesting webhook message...")
test_payload = {
    "entry": [{
        "id": "test",
        "changes": [{
            "field": "messages",
            "value": {
                "messages": [{
                    "id": "test_msg_001",
                    "from": "919106657919",
                    "type": "text",
                    "timestamp": "1753774800",
                    "text": {"body": "Hello"}
                }]
            }
        }]
    }]
}

response = requests.post(webhook_url, 
                        json=test_payload,
                        headers={'Content-Type': 'application/json'})
print(f"POST Response: {response.status_code} - {response.text}")
