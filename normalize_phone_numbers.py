
#!/usr/bin/env python3
"""
Phone number normalization utility for WhatsApp system
Normalizes all phone numbers to consistent format (without + prefix)
"""

import os
import re
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from urllib.parse import urlparse

# Load environment variables
load_dotenv()

def normalize_phone_number(phone):
    """
    Normalize phone number to consistent format (without + prefix)
    
    Args:
        phone (str): Phone number in any format
        
    Returns:
        str: Normalized phone number without + prefix
    """
    if not phone:
        return phone
    
    # Convert to string and strip whitespace
    phone = str(phone).strip()
    
    # Remove + prefix if present
    if phone.startswith('+'):
        phone = phone[1:]
    
    # Remove any non-digit characters except the leading +
    phone = re.sub(r'[^\d]', '', phone)
    
    # Handle 10-digit Indian numbers (add country code 91)
    if len(phone) == 10 and phone.isdigit() and not phone.startswith(('91', '1')):
        phone = '91' + phone
    
    return phone

def denormalize_phone_number(phone):
    """
    Add + prefix for E.164 format when needed for external APIs
    
    Args:
        phone (str): Normalized phone number
        
    Returns:
        str: Phone number with + prefix for E.164 format
    """
    if not phone:
        return phone
    
    normalized = normalize_phone_number(phone)
    return '+' + normalized if normalized and not normalized.startswith('+') else phone

def normalize_existing_phone_numbers():
    """
    Normalize all existing phone numbers in the database
    """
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
        
        print("📱 === NORMALIZING PHONE NUMBERS IN DATABASE ===")
        print("=" * 55)
        
        # Tables that contain phone numbers
        tables_to_update = [
            {'table': 'contacts', 'column': 'phone_number'},
            {'table': 'chat_logs', 'column': 'from_number'},
            {'table': 'chat_logs', 'column': 'to_number'},
            {'table': 'abandoned_carts', 'column': 'phone_number'},
            {'table': 'test_pathway_chat_logs', 'column': 'phone_number'},
            {'table': 'user_sessions', 'column': 'phone_number'},
            {'table': 'users', 'column': 'whatsapp_phone'},
            {'table': 'whatsapp_business_accounts', 'column': 'phone_number'},
            {'table': 'phone_numbers', 'column': 'display_phone_number'}
        ]
        
        total_updated = 0
        
        for table_info in tables_to_update:
            table = table_info['table']
            column = table_info['column']
            
            try:
                # Check if table and column exist
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = %s AND column_name = %s
                """, (table, column))
                
                if not cursor.fetchone():
                    print(f"⚠️  Skipping {table}.{column} - column doesn't exist")
                    continue
                
                # Get all records with phone numbers
                cursor.execute(f"""
                    SELECT id, {column} 
                    FROM {table} 
                    WHERE {column} IS NOT NULL AND {column} != ''
                """)
                
                records = cursor.fetchall()
                updated_count = 0
                
                print(f"\n🔄 Processing {table}.{column} - {len(records)} records")
                
                for record in records:
                    original_phone = record[column]
                    normalized_phone = normalize_phone_number(original_phone)
                    
                    if original_phone != normalized_phone:
                        # Update the record
                        cursor.execute(f"""
                            UPDATE {table} 
                            SET {column} = %s 
                            WHERE id = %s
                        """, (normalized_phone, record['id']))
                        
                        updated_count += 1
                        print(f"   📞 {original_phone} → {normalized_phone}")
                
                if updated_count > 0:
                    conn.commit()
                    print(f"✅ Updated {updated_count} records in {table}.{column}")
                    total_updated += updated_count
                else:
                    print(f"✅ No updates needed for {table}.{column}")
                
            except Exception as table_error:
                print(f"❌ Error processing {table}.{column}: {str(table_error)}")
                conn.rollback()
                continue
        
        cursor.close()
        conn.close()
        
        print(f"\n🎉 Phone number normalization completed!")
        print(f"📊 Total records updated: {total_updated}")
        print(f"💡 All phone numbers are now stored without + prefix")
        
        return True
        
    except Exception as e:
        print(f"❌ Error normalizing phone numbers: {str(e)}")
        return False

if __name__ == "__main__":
    success = normalize_existing_phone_numbers()
    if success:
        print("\n✅ Run this script completed successfully!")
        print("💡 You can now use the normalize_phone_number() function in your app")
    else:
        print("\n❌ Normalization failed")
