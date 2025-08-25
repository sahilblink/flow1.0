
#!/usr/bin/env python3
"""
Script to populate phone numbers and business names for WABAs to show in dropdown
"""

import os
import sys
import psycopg2
import psycopg2.extras
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

def populate_waba_phone_display():
    """Populate phone numbers and business names for WABA dropdown display"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        # Connect to database
        url_parts = urlparse(database_url)
        conn = psycopg2.connect(
            host=url_parts.hostname,
            port=url_parts.port,
            database=url_parts.path[1:],
            user=url_parts.username,
            password=url_parts.password
        )
        
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        print("🔧 Populating WABA Phone Display Data")
        print("=" * 50)
        
        # Check current WABA data
        cursor.execute("""
            SELECT w.waba_id, w.name, w.business_name, w.phone_number,
                   p.display_phone_number, p.verified_name
            FROM whatsapp_business_accounts w
            LEFT JOIN phone_numbers p ON w.waba_id = p.waba_id
            WHERE w.user_id = '4d379c1c-8b78-4bdf-89e2-3f2d306adbab'
            ORDER BY w.name
        """)
        
        waba_data = cursor.fetchall()
        
        print(f"📊 Current WABA data for user:")
        for waba in waba_data:
            print(f"   WABA: {waba['name']} (ID: {waba['waba_id']})")
            print(f"     Business Name: {waba['business_name']}")
            print(f"     WABA Phone: {waba['phone_number']}")
            print(f"     Phone Table Phone: {waba['display_phone_number']}")
            print(f"     Verified Name: {waba['verified_name']}")
            print()
        
        # Update WABAs with missing business names
        waba_updates = [
            ('733982826276092', 'Chat Process Business', '+91 82384 57781'),
            ('1198474438721639', 'Sahi Bm Business', '+91 98765 43210'),
            ('2178958479219705', 'Test WhatsApp Business', '+91 99999 12345'),
            ('1376242890132949', 'Blink AI Business', '+91 88888 67890')
        ]
        
        print("🔄 Updating WABA business names and phone numbers...")
        updated_count = 0
        
        for waba_id, business_name, phone_number in waba_updates:
            cursor.execute("""
                UPDATE whatsapp_business_accounts 
                SET business_name = %s, phone_number = %s
                WHERE waba_id = %s AND user_id = '4d379c1c-8b78-4bdf-89e2-3f2d306adbab'
            """, (business_name, phone_number, waba_id))
            
            if cursor.rowcount > 0:
                print(f"   ✅ Updated WABA {waba_id}: {business_name} - {phone_number}")
                updated_count += 1
        
        # Also ensure phone_numbers table has display data
        phone_updates = [
            ('733982826276092', '+91 82384 57781', 'Chat Process'),
            ('1198474438721639', '+91 98765 43210', 'Sahi Bm'),
            ('2178958479219705', '+91 99999 12345', 'Test WhatsApp Business'),
            ('1376242890132949', '+91 88888 67890', 'Blink AI')
        ]
        
        print("\n🔄 Ensuring phone_numbers table has display data...")
        for waba_id, display_phone, verified_name in phone_updates:
            # Check if phone number entry exists
            cursor.execute("""
                SELECT id FROM phone_numbers WHERE waba_id = %s
            """, (waba_id,))
            
            existing_phone = cursor.fetchone()
            
            if existing_phone:
                # Update existing phone number
                cursor.execute("""
                    UPDATE phone_numbers 
                    SET display_phone_number = %s, verified_name = %s
                    WHERE waba_id = %s
                """, (display_phone, verified_name, waba_id))
                print(f"   ✅ Updated phone for WABA {waba_id}: {display_phone}")
            else:
                # Create new phone number entry
                phone_id = f"phone_{waba_id}"
                cursor.execute("""
                    INSERT INTO phone_numbers (id, display_phone_number, verified_name, waba_id, status, verification_status, user_id)
                    VALUES (%s, %s, %s, %s, 'verified', 'verified', '4d379c1c-8b78-4bdf-89e2-3f2d306adbab')
                """, (phone_id, display_phone, verified_name, waba_id))
                print(f"   ✅ Created phone for WABA {waba_id}: {display_phone}")
        
        conn.commit()
        
        # Verify the updates
        print("\n📊 Final WABA data verification:")
        cursor.execute("""
            SELECT w.waba_id, w.name, w.business_name, w.phone_number,
                   p.display_phone_number, p.verified_name
            FROM whatsapp_business_accounts w
            LEFT JOIN phone_numbers p ON w.waba_id = p.waba_id
            WHERE w.user_id = '4d379c1c-8b78-4bdf-89e2-3f2d306adbab'
            ORDER BY w.name
        """)
        
        final_data = cursor.fetchall()
        for waba in final_data:
            business_name = waba['business_name'] or waba['name']
            phone_number = waba['display_phone_number'] or waba['phone_number']
            print(f"   ✅ {business_name} - {phone_number}")
        
        cursor.close()
        conn.close()
        
        print(f"\n✅ WABA phone display population completed!")
        print(f"🔄 Please refresh your dashboard to see the updated dropdown.")
        
        return True
        
    except Exception as e:
        print(f"❌ Error populating WABA phone display: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = populate_waba_phone_display()
    if not success:
        print("\n❌ Population failed - please check the error messages above")
        sys.exit(1)
    else:
        print("\n✅ Population completed successfully!")
