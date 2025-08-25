
#!/usr/bin/env python3
"""
Comprehensive phone number sync script to fix WABA-phone associations
"""

import os
import sys
import requests
from dotenv import load_dotenv
from datetime import datetime

# Add the current directory to Python path to import models
sys.path.append('.')

# Load environment variables
load_dotenv()

def comprehensive_phone_sync():
    """Sync phone numbers from Meta API and fix all associations"""
    
    print("🔄 COMPREHENSIVE PHONE NUMBER SYNC FROM META API")
    print("============================================================")
    
    # Import required modules
    from app import app, db
    from models import WhatsAppBusinessAccount, PhoneNumber, BusinessManagerAccount
    
    # Get access token
    access_token = os.environ.get('META_ACCESS_TOKEN')
    if not access_token or access_token == 'YOUR_FRESH_TOKEN_HERE':
        print("❌ META_ACCESS_TOKEN not configured properly")
        return False
    
    with app.app_context():
        try:
            # Get all WABAs from database
            wabas = db.session.query(WhatsAppBusinessAccount).all()
            print(f"📱 Found {len(wabas)} WABAs in database")
            
            for waba in wabas:
                print(f"\n🔸 Processing WABA: {waba.name} (ID: {waba.waba_id})")
                
                # Get phone numbers from Meta API for this WABA
                try:
                    phones_url = f"https://graph.facebook.com/v18.0/{waba.waba_id}/phone_numbers"
                    phones_params = {'access_token': access_token}
                    
                    phones_response = requests.get(phones_url, params=phones_params, timeout=20)
                    
                    if phones_response.status_code == 200:
                        phones_data = phones_response.json()
                        phones = phones_data.get('data', [])
                        
                        print(f"   📞 Meta API returned {len(phones)} phones")
                        
                        if phones:
                            for phone in phones:
                                phone_id = phone.get('id')
                                display_phone = phone.get('display_phone_number')
                                verified_name = phone.get('verified_name', 'Unknown')
                                status = phone.get('status', 'unknown')
                                verification_status = phone.get('verification_status', 'unknown')
                                
                                print(f"   📲 Updating phone {phone_id}: {display_phone}")
                                
                                # Check if phone already exists
                                existing_phone = db.session.query(PhoneNumber).filter_by(id=phone_id).first()
                                
                                if existing_phone:
                                    # Update existing phone record
                                    if existing_phone.waba_id != waba.waba_id:
                                        print(f"      ⚠️  Phone was linked to WABA {existing_phone.waba_id}, updating to {waba.waba_id}")
                                    
                                    existing_phone.phone_number_id = phone_id  # Store Meta API phone_number_id
                                    existing_phone.display_phone_number = display_phone
                                    existing_phone.verified_name = verified_name
                                    existing_phone.status = status
                                    existing_phone.verification_status = verification_status
                                    existing_phone.waba_id = waba.waba_id
                                    existing_phone.user_id = waba.user_id
                                    existing_phone.last_synced = datetime.utcnow()
                                    print(f"      ✅ Updated existing record")
                                else:
                                    # Create new phone record
                                    new_phone = PhoneNumber(
                                        id=phone_id,
                                        phone_number_id=phone_id,  # Store Meta API phone_number_id
                                        display_phone_number=display_phone,
                                        verified_name=verified_name,
                                        status=status,
                                        verification_status=verification_status,
                                        waba_id=waba.waba_id,
                                        user_id=waba.user_id,
                                        created_at=datetime.utcnow(),
                                        last_synced=datetime.utcnow()
                                    )
                                    db.session.add(new_phone)
                                    print(f"      ✅ Created new record")
                                
                                # Update WABA with phone info if needed
                                if not waba.phone_number or not waba.phone_number_id:
                                    waba.phone_number = display_phone
                                    waba.phone_number_id = phone_id
                                    print(f"      📝 Updated WABA phone info")
                        else:
                            print(f"   ⚠️  No phone numbers found for WABA {waba.waba_id}")
                    
                    else:
                        print(f"   ❌ Meta API error for WABA {waba.waba_id}: {phones_response.status_code}")
                        print(f"      Response: {phones_response.text}")
                
                except Exception as api_error:
                    print(f"   ❌ Error fetching phones for WABA {waba.waba_id}: {str(api_error)}")
            
            # Clean up orphaned phone records that don't belong to any WABA
            print(f"\n🧹 Cleaning up old test phone records...")
            orphaned_phones = db.session.query(PhoneNumber).filter(
                PhoneNumber.display_phone_number.like('%98765%')
            ).all()
            
            for orphaned_phone in orphaned_phones:
                print(f"   🗑️  Removing test phone: {orphaned_phone.display_phone_number}")
                db.session.delete(orphaned_phone)
            
            # Commit all changes
            db.session.commit()
            
            # Final verification
            print(f"\n📊 Final verification:")
            updated_wabas = db.session.query(WhatsAppBusinessAccount).all()
            phone_count = 0
            
            for waba in updated_wabas:
                phones = db.session.query(PhoneNumber).filter_by(waba_id=waba.waba_id).all()
                status = "✅" if phones else "⚠️"
                print(f"   {status} {waba.name} (ID: {waba.waba_id}) - {len(phones)} phone(s)")
                for phone in phones:
                    print(f"      📱 {phone.display_phone_number} (ID: {phone.id})")
                phone_count += len(phones)
            
            print(f"\n✅ Sync completed!")
            print(f"📊 Updated {phone_count} phone numbers")
            print(f"🔄 Please refresh your dashboard to see the updated phone numbers")
            
            return True
            
        except Exception as e:
            print(f"❌ Error during comprehensive sync: {str(e)}")
            db.session.rollback()
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    print("Starting comprehensive phone number sync...")
    success = comprehensive_phone_sync()
    
    if success:
        print("\n✅ Phone sync completed successfully!")
    else:
        print("\n❌ Phone sync failed. Check the error messages above.")
