#!/usr/bin/env python3
"""
Test Meta WhatsApp Message Sending
"""

import os
import requests
import json
from datetime import datetime

def test_direct_message_send():
    """Test sending a message directly via Meta API"""
    access_token = os.environ.get('META_ACCESS_TOKEN')
    phone_number_id = "637499052789638"  # Your main phone number
    test_recipient = "+919876543210"  # Change this to your test number
    
    if not access_token:
        print("❌ META_ACCESS_TOKEN not found")
        return False
    
    try:
        url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            "messaging_product": "whatsapp",
            "to": test_recipient,
            "type": "text",
            "text": {
                "body": f"🤖 Direct Meta API Test - {datetime.now().strftime('%H:%M:%S')} - If you receive this, your Meta integration is working!"
            }
        }
        
        print(f"📤 Sending test message to {test_recipient} via Meta API...")
        print(f"📞 Using phone number ID: {phone_number_id}")
        
        response = requests.post(url, headers=headers, json=data, timeout=15)
        
        print(f"📊 Response Status: {response.status_code}")
        print(f"📊 Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            message_id = result.get('messages', [{}])[0].get('id', 'Unknown')
            print(f"✅ SUCCESS! Message sent! Meta Message ID: {message_id}")
            print(f"📱 Check your WhatsApp at {test_recipient} for the message")
            return True
        else:
            print(f"❌ FAILED: {response.status_code}")
            error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
            print(f"Error details: {error_data}")
            return False
            
    except Exception as e:
        print(f"❌ Exception during message send: {str(e)}")
        return False

def test_webhook_endpoint():
    """Test if webhook endpoint is responding"""
    try:
        webhook_url = f"https://{os.environ.get('REPLIT_DEV_DOMAIN')}/whatsapp/webhook"
        verify_token = os.environ.get('WHATSAPP_VERIFY_TOKEN')
        
        # Test webhook verification (GET request)
        print(f"🔍 Testing webhook verification at: {webhook_url}")
        
        params = {
            'hub.mode': 'subscribe',
            'hub.challenge': 'test_challenge_12345',
            'hub.verify_token': verify_token
        }
        
        response = requests.get(webhook_url, params=params, timeout=10)
        
        if response.status_code == 200 and response.text == 'test_challenge_12345':
            print("✅ Webhook verification working correctly!")
            return True
        else:
            print(f"❌ Webhook verification failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Webhook test error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🧪 Meta WhatsApp Direct Message Test")
    print("=" * 40)
    
    # Test webhook first
    webhook_ok = test_webhook_endpoint()
    
    print("\n" + "=" * 40)
    
    # Test direct message sending
    if webhook_ok:
        print("📤 Testing direct message sending...")
        message_ok = test_direct_message_send()
        
        if message_ok:
            print("\n🎉 SUCCESS! Your Meta WhatsApp integration is working!")
            print("📱 Check your phone for the test message")
        else:
            print("\n❌ Message sending failed - check error details above")
    else:
        print("❌ Webhook verification failed - fix webhook setup first")