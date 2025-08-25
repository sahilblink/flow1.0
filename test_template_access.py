
#!/usr/bin/env python3
"""
Test script to verify WhatsApp template access and WABA configuration
"""

import os
import requests
import sys

def test_template_access():
    """Test if we can access templates from the configured WABA"""
    
    # Get environment variables
    waba_id = os.environ.get('WABA_ID')
    access_token = os.environ.get('META_ACCESS_TOKEN')
    phone_number_id = os.environ.get('PHONE_NUMBER_ID')
    
    print("🔍 Testing WhatsApp Business API Configuration")
    print(f"WABA_ID: {waba_id}")
    print(f"PHONE_NUMBER_ID: {phone_number_id}")
    print(f"ACCESS_TOKEN: {'✅ Set' if access_token else '❌ Not set'}")
    print()
    
    if not waba_id or not access_token:
        print("❌ Missing required environment variables")
        print("Please update your .env file with:")
        print("WABA_ID=137624289013294")
        print("META_ACCESS_TOKEN=your_token_here")
        print("PHONE_NUMBER_ID=your_phone_id_here")
        return False
    
    try:
        # Test 1: Fetch message templates
        print("🧪 Test 1: Fetching message templates...")
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        params = {'access_token': access_token, 'limit': 50}
        response = requests.get(url, params=params, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            templates = data.get('data', [])
            print(f"✅ Successfully fetched {len(templates)} templates")
            
            # Look for template7
            template7 = None
            for template in templates:
                if template.get('name') == 'template7':
                    template7 = template
                    break
            
            if template7:
                print(f"✅ Found template7:")
                print(f"   Name: {template7.get('name')}")
                print(f"   Status: {template7.get('status')}")
                print(f"   Language: {template7.get('language')}")
                print(f"   Category: {template7.get('category')}")
            else:
                print("❌ template7 NOT found in this WABA")
                print("Available templates:")
                for template in templates[:5]:
                    print(f"   - {template.get('name')} ({template.get('status')})")
        else:
            print(f"❌ Failed to fetch templates: {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        # Test 2: Validate phone number belongs to WABA
        print("\n🧪 Test 2: Validating phone number...")
        if phone_number_id:
            phone_url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
            phone_response = requests.get(phone_url, params={'access_token': access_token}, timeout=15)
            
            if phone_response.status_code == 200:
                phone_data = phone_response.json()
                phones = phone_data.get('data', [])
                print(f"✅ Found {len(phones)} phone numbers in this WABA:")
                
                phone_found = False
                for phone in phones:
                    print(f"   - {phone.get('display_phone_number')} (ID: {phone.get('id')})")
                    if phone.get('id') == phone_number_id:
                        phone_found = True
                        print(f"     ✅ This matches your configured PHONE_NUMBER_ID")
                
                if not phone_found and phone_number_id != 'your_phone_number_id_here':
                    print(f"⚠️  Your configured PHONE_NUMBER_ID ({phone_number_id}) not found in this WABA")
                    print("Please update PHONE_NUMBER_ID to one of the IDs listed above")
            else:
                print(f"⚠️  Could not validate phone numbers: {phone_response.status_code}")
        else:
            print("⚠️  PHONE_NUMBER_ID not configured")
        
        print("\n✅ Template access test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during template access test: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_template_access()
    sys.exit(0 if success else 1)
