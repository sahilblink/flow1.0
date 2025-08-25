
#!/usr/bin/env python3
import os
import requests
import json
from datetime import datetime

def check_meta_token():
    """Check if META_ACCESS_TOKEN is valid and get token info"""
    
    # Get token from environment
    token = os.environ.get('META_ACCESS_TOKEN')
    
    if not token:
        print("❌ No META_ACCESS_TOKEN found in environment")
        return False
    
    print(f"🔍 Checking token: {token[:20]}...{token[-10:]}")
    print(f"📅 Check time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test 1: Basic token validation
    print("\n1️⃣ Testing basic token validation...")
    try:
        url = "https://graph.facebook.com/me"
        params = {'access_token': token}
        response = requests.get(url, params=params, timeout=10)
        
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            user_data = response.json()
            print(f"   ✅ Token is VALID")
            print(f"   User ID: {user_data.get('id', 'Unknown')}")
            print(f"   User Name: {user_data.get('name', 'Unknown')}")
        elif response.status_code == 400:
            error_data = response.json()
            error_code = error_data.get('error', {}).get('code')
            error_message = error_data.get('error', {}).get('message', 'Unknown error')
            
            if error_code == 190:
                print(f"   ❌ Token is EXPIRED or INVALID (Error 190)")
                print(f"   Error: {error_message}")
                return False
            else:
                print(f"   ❌ Token error (Code {error_code}): {error_message}")
                return False
        else:
            print(f"   ❌ Unexpected response: {response.text}")
            return False
            
    except Exception as e:
        print(f"   ❌ Request failed: {str(e)}")
        return False
    
    # Test 2: Check permissions
    print("\n2️⃣ Testing token permissions...")
    try:
        url = "https://graph.facebook.com/me/permissions"
        params = {'access_token': token}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            permissions_data = response.json()
            granted_permissions = [
                p['permission'] for p in permissions_data.get('data', [])
                if p.get('status') == 'granted'
            ]
            
            print(f"   ✅ Permissions check successful")
            print(f"   Granted permissions: {len(granted_permissions)}")
            
            # Check for WhatsApp specific permissions
            whatsapp_perms = [p for p in granted_permissions if 'whatsapp' in p.lower()]
            business_perms = [p for p in granted_permissions if 'business' in p.lower()]
            
            print(f"   WhatsApp permissions: {whatsapp_perms}")
            print(f"   Business permissions: {business_perms}")
            
        else:
            print(f"   ⚠️ Permissions check failed: {response.status_code}")
            
    except Exception as e:
        print(f"   ⚠️ Permissions check error: {str(e)}")
    
    # Test 3: Check WhatsApp Business Account access
    print("\n3️⃣ Testing WhatsApp Business Account access...")
    try:
        # Try to access the configured WABA
        waba_id = os.environ.get('WABA_ID') or os.environ.get('WABA_ID_2')
        if waba_id:
            url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
            params = {'access_token': token}
            response = requests.get(url, params=params, timeout=10)
            
            print(f"   WABA ID: {waba_id}")
            print(f"   Status Code: {response.status_code}")
            
            if response.status_code == 200:
                phone_data = response.json()
                phones = phone_data.get('data', [])
                print(f"   ✅ WABA access successful")
                print(f"   Phone numbers found: {len(phones)}")
                for phone in phones:
                    print(f"     - {phone.get('display_phone_number', 'Unknown')} ({phone.get('verified_name', 'Unknown')})")
            else:
                print(f"   ❌ WABA access failed: {response.text}")
                
        else:
            print(f"   ⚠️ No WABA_ID configured in environment")
            
    except Exception as e:
        print(f"   ❌ WABA test error: {str(e)}")
    
    # Test 4: Token expiry information (if available)
    print("\n4️⃣ Checking token expiry info...")
    try:
        url = "https://graph.facebook.com/oauth/access_token_info"
        params = {'access_token': token}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            token_info = response.json()
            expires_at = token_info.get('expires_at')
            if expires_at:
                expire_date = datetime.fromtimestamp(expires_at)
                time_left = expire_date - datetime.now()
                
                print(f"   ✅ Token expires at: {expire_date.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   Time remaining: {time_left}")
                
                if time_left.days < 7:
                    print(f"   ⚠️ Token expires soon! ({time_left.days} days left)")
            else:
                print(f"   ℹ️ Long-lived token (no expiry info)")
        else:
            print(f"   ⚠️ Could not get token expiry info: {response.status_code}")
            
    except Exception as e:
        print(f"   ⚠️ Token expiry check error: {str(e)}")
    
    print("\n" + "="*60)
    print("🏁 TOKEN CHECK COMPLETE")
    print("="*60)
    
    return True

if __name__ == "__main__":
    check_meta_token()
