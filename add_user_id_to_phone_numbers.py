
#!/usr/bin/env python3
"""
Add user_id column to phone_numbers table for multi-user support
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_user_id_to_phone_numbers():
    """Add user_id column to phone_numbers table and populate it"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        print(f"🔗 Connecting to database...")
        engine = create_engine(database_url)
        
        print("🔄 Adding user_id column to phone_numbers table...")
        
        # Add user_id column
        add_column_sql = """
        ALTER TABLE phone_numbers 
        ADD COLUMN IF NOT EXISTS user_id VARCHAR(36);
        """
        
        with engine.connect() as connection:
            # Add the column
            connection.execute(text(add_column_sql))
            print("✅ user_id column added successfully!")
            
            # Populate user_id by linking through WABA relationships
            populate_sql = """
            UPDATE phone_numbers 
            SET user_id = w.user_id 
            FROM whatsapp_business_accounts w 
            WHERE phone_numbers.waba_id = w.waba_id 
            AND phone_numbers.user_id IS NULL;
            """
            
            result = connection.execute(text(populate_sql))
            rows_updated = result.rowcount
            print(f"✅ Updated {rows_updated} phone numbers with user_id")
            
            connection.commit()
        
        # Verify the column was added and populated
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'phone_numbers' AND column_name = 'user_id';
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            column_info = result.fetchone()
            
            if column_info:
                print(f"\n📋 user_id column details:")
                print(f"   • Name: {column_info[0]}")
                print(f"   • Type: {column_info[1]}")
                print(f"   • Nullable: {column_info[2]}")
                print(f"   • Default: {column_info[3] or 'NULL'}")
            else:
                print("❌ user_id column not found after creation")
                return False
        
        # Check phone numbers with user associations
        check_sql = """
        SELECT p.id, p.display_phone_number, p.waba_id, p.user_id, w.name as waba_name
        FROM phone_numbers p
        LEFT JOIN whatsapp_business_accounts w ON p.waba_id = w.waba_id
        ORDER BY p.display_phone_number;
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(check_sql))
            phone_records = result.fetchall()
            
            print(f"\n📞 Phone numbers with user associations:")
            print("-" * 80)
            for phone in phone_records:
                user_status = "✅ LINKED" if phone[3] else "❌ MISSING"
                print(f"   • {phone[1]:<15} | WABA: {phone[4]:<20} | {user_status}")
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error adding user_id column: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_user_id_to_phone_numbers()
    if success:
        print("\n🎉 Migration completed successfully!")
        print("💡 The user_id column has been added to phone_numbers table")
        print("🔗 Phone numbers are now properly linked to users")
        print("🔄 You can now access the manage phones functionality")
        sys.exit(0)
    else:
        print("\n💥 Migration failed!")
        sys.exit(1)
