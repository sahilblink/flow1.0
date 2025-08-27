#!/usr/bin/env python3
"""
Meta WhatsApp Business API Setup Verification Tool
Helps verify webhook, app permissions, and phone number configuration
"""

import os
import requests
import json
from datetime import datetime

def check_meta_access_token():
    """Check if Meta access token is configured and valid"""
    access_token = os.environ.get('META_ACCESS_TOKEN')
    if not access_token:
        print("❌ META_ACCESS_TOKEN not found in environment")
        return False
    
    print(f"✅ META_ACCESS_TOKEN configured: {access_token[:20]}...")
    
    # Test token validity by making a simple API call
    try:
        url = f"https://graph.facebook.com/v18.0/me?access_token={access_token}"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Token is valid. App ID: {data.get('id', 'Unknown')}")
            return True
        else:
            print(f"❌ Token validation failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error validating token: {str(e)}")
        return False

def check_webhook_verification():
    """Check webhook verification token"""
    verify_token = os.environ.get('WHATSAPP_VERIFY_TOKEN')
    if not verify_token:
        print("❌ WHATSAPP_VERIFY_TOKEN not found in environment")
        return False
    
    print(f"✅ WHATSAPP_VERIFY_TOKEN configured: {verify_token[:10]}...")
    return True

def get_current_replit_url():
    """Get current Replit deployment URL"""
    replit_url = os.environ.get('REPLIT_DEV_DOMAIN')
    if replit_url:
        webhook_url = f"https://{replit_url}/whatsapp/webhook"
        print(f"📡 Your webhook URL should be: {webhook_url}")
        return webhook_url
    else:
        print("❌ Could not determine Replit URL")
        return None

def check_waba_phone_numbers(access_token, waba_id):
    """Check phone numbers associated with WABA"""
    try:
        url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
        params = {
            'access_token': access_token
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            phone_numbers = data.get('data', [])
            
            print(f"\n📱 Phone Numbers for WABA {waba_id}:")
            for phone in phone_numbers:
                print(f"  📞 {phone.get('display_phone_number')} (ID: {phone.get('id')})")
                print(f"     Status: {phone.get('status', 'Unknown')}")
                print(f"     Verified: {phone.get('verified_name', 'Not verified')}")
                print(f"     Quality Rating: {phone.get('quality_rating', 'Unknown')}")
                print()
            
            return phone_numbers
        else:
            print(f"❌ Failed to get phone numbers: {response.status_code} - {response.text}")
            return []
            
    except Exception as e:
        print(f"❌ Error checking phone numbers: {str(e)}")
        return []

def test_message_sending(access_token, phone_number_id, test_recipient):
    """Test sending a message via Meta API"""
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
                "body": f"🤖 Test message from your WhatsApp Bot - {datetime.now().strftime('%H:%M:%S')}"
            }
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=15)
        
        if response.status_code == 200:
            result = response.json()
            message_id = result.get('messages', [{}])[0].get('id', 'Unknown')
            print(f"✅ Test message sent successfully! Message ID: {message_id}")
            return True
        else:
            print(f"❌ Failed to send test message: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error sending test message: {str(e)}")
        return False

def main():
    """Main verification function"""
    print("🔍 Meta WhatsApp Business API Setup Verification")
    print("=" * 50)
    
    # Check access token
    if not check_meta_access_token():
        print("\n❌ Cannot proceed without valid META_ACCESS_TOKEN")
        return
    
    # Check verify token
    check_webhook_verification()
    
    # Show webhook URL
    webhook_url = get_current_replit_url()
    
    # Get WABA info from environment or database
    access_token = os.environ.get('META_ACCESS_TOKEN')
    
    print(f"\n📋 Meta Developer Console Setup Checklist:")
    print(f"1. Webhook URL: {webhook_url}")
    print(f"2. Verify Token: {os.environ.get('WHATSAPP_VERIFY_TOKEN', 'NOT_SET')}")
    print(f"3. Webhook Fields: messages, message_deliveries, message_reads")
    print(f"4. App Review: WhatsApp Business Messaging permission")
    
    # Example WABAs from your database
    test_wabas = ["733982826276092", "1376242890132949"]
    
    for waba_id in test_wabas:
        print(f"\n🔍 Checking WABA: {waba_id}")
        phone_numbers = check_waba_phone_numbers(access_token, waba_id)
        
        if phone_numbers:
            print(f"\n🧪 To test message sending, use this command:")
            phone_id = phone_numbers[0].get('id')
            print(f"Test command: test_message_sending('{access_token}', '{phone_id}', '+919876543210')")

if __name__ == "__main__":
    main()