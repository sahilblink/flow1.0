#!/usr/bin/env python3
import os
import subprocess

# Update the META_ACCESS_TOKEN in environment
new_token = "EAAGDxhDdaYYBPMtWbCaKylpbsNuIr1itKqO4mkBTYXccEe9ZBK391lzIrGQztLN08zixJZBbKba5XUrabZCL9FpWO8LAC5mezP8MuTZCjhNl93VaF1m3vPyHLOY1LZBuHKW08wR0lAdlZCyORC3YSlVV3QKo9Tp0IW8C1vZCvLZCQavoZBtDsBoZAsjiZA0Dn1czZCjMbZAJcQlouYEJor6ZCB6jAvQSEErADQoIsB2zA6ZBPxTXwZDZD"

# Set environment variable
os.environ['META_ACCESS_TOKEN'] = new_token

print(f"✓ Updated META_ACCESS_TOKEN")
print(f"First 20 characters: {new_token[:20]}")
print(f"Last 20 characters: {new_token[-20:]}")

# Test with a simple API call to verify token works
import requests
try:
    waba_id = "733982826276092"
    url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
    response = requests.get(url, params={'access_token': new_token})
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Token verification successful")
        print(f"Found {len(data.get('data', []))} phone numbers")
    else:
        print(f"✗ Token verification failed: {response.status_code}")
        print(f"Response: {response.text}")
        
except Exception as e:
    print(f"✗ Error testing token: {str(e)}")