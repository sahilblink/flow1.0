
#!/usr/bin/env python3
"""
Verify that phone number deduplication worked correctly
"""

import os
import sys
from dotenv import load_dotenv

# Add current directory to path for imports
sys.path.append('.')

# Load environment variables
load_dotenv()

def verify_phone_fix():
    """Verify phone number deduplication and constraints"""
    from app import app, db
    from models import PhoneNumber, WhatsAppBusinessAccount
    
    with app.app_context():
        try:
            print("📱 === VERIFYING PHONE NUMBER FIX ===")
            print("=" * 45)
            
            # Check for duplicates
            print("\n🔍 Checking for duplicate phone numbers...")
            
            duplicates = db.session.query(
                PhoneNumber.display_phone_number,
                PhoneNumber.user_id,
                db.func.count(PhoneNumber.id).label('count')
            ).filter(
                PhoneNumber.display_phone_number.isnot(None),
                PhoneNumber.user_id.isnot(None)
            ).group_by(
                PhoneNumber.display_phone_number,
                PhoneNumber.user_id
            ).having(
                db.func.count(PhoneNumber.id) > 1
            ).all()
            
            if duplicates:
                print(f"⚠️  Found {len(duplicates)} duplicate groups:")
                for dup in duplicates:
                    print(f"   📞 {dup.display_phone_number} (User: {dup.user_id}) - {dup.count} records")
                return False
            else:
                print("✅ No duplicate phone numbers found!")
            
            # Show phone distribution
            print("\n📊 Phone number distribution by WABA:")
            
            phone_stats = db.session.query(
                WhatsAppBusinessAccount.name,
                WhatsAppBusinessAccount.waba_id,
                db.func.count(PhoneNumber.id).label('phone_count')
            ).outerjoin(
                PhoneNumber, WhatsAppBusinessAccount.waba_id == PhoneNumber.waba_id
            ).group_by(
                WhatsAppBusinessAccount.name,
                WhatsAppBusinessAccount.waba_id
            ).order_by(
                WhatsAppBusinessAccount.name
            ).all()
            
            total_phones = 0
            for stat in phone_stats:
                count = stat.phone_count or 0
                total_phones += count
                status = "✅" if count > 0 else "⚠️"
                print(f"   {status} {stat.name} (ID: {stat.waba_id}) - {count} phone(s)")
            
            print(f"\n📱 Total unique phone numbers: {total_phones}")
            
            # Test constraint (try to insert duplicate)
            print(f"\n🔒 Testing unique constraint...")
            
            try:
                # Try to create a duplicate phone
                test_phone = PhoneNumber(
                    id="test_duplicate_123",
                    display_phone_number="+1 555 TEST",
                    user_id="test_user_id",
                    waba_id="test_waba_id"
                )
                db.session.add(test_phone)
                db.session.flush()
                
                # Create another with same phone + user
                test_phone2 = PhoneNumber(
                    id="test_duplicate_456", 
                    display_phone_number="+1 555 TEST",
                    user_id="test_user_id",
                    waba_id="test_waba_id"
                )
                db.session.add(test_phone2)
                db.session.flush()
                
                # If we get here, constraint didn't work
                db.session.rollback()
                print("❌ Unique constraint is NOT working - duplicates allowed!")
                return False
                
            except Exception as e:
                db.session.rollback()
                if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                    print("✅ Unique constraint is working - duplicates prevented!")
                else:
                    print(f"⚠️  Unexpected error: {e}")
            
            print(f"\n✅ Phone number fix verification completed!")
            return True
            
        except Exception as e:
            print(f"❌ Error during verification: {str(e)}")
            return False

if __name__ == "__main__":
    success = verify_phone_fix()
    if success:
        print("\n🎉 All phone number checks passed!")
    else:
        print("\n❌ Some issues found - check output above")
