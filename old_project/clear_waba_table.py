
#!/usr/bin/env python3
"""
Script to remove all data from whatsapp_business_accounts table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def clear_waba_table():
    """Remove all data from whatsapp_business_accounts table"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        engine = create_engine(database_url)
        
        print("🔄 Starting to clear whatsapp_business_accounts table...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        with engine.connect() as connection:
            # Start transaction
            trans = connection.begin()
            
            try:
                # First, count existing records
                count_result = connection.execute(text("SELECT COUNT(*) FROM whatsapp_business_accounts"))
                record_count = count_result.fetchone()[0]
                print(f"📊 Found {record_count} records in whatsapp_business_accounts table")
                
                if record_count == 0:
                    print("✅ Table is already empty")
                    trans.rollback()
                    return True
                
                # Confirm deletion
                print(f"⚠️  This will DELETE all {record_count} records from whatsapp_business_accounts table")
                confirm = input("Type 'DELETE' to confirm this operation: ").strip()
                
                if confirm != "DELETE":
                    print("❌ Operation cancelled by user")
                    trans.rollback()
                    return False
                
                # Delete all phone_numbers first (foreign key constraint)
                phone_delete_result = connection.execute(text("""
                    DELETE FROM phone_numbers 
                    WHERE waba_internal_id IN (
                        SELECT waba_internal_id FROM whatsapp_business_accounts
                    )
                """))
                deleted_phones = phone_delete_result.rowcount
                print(f"🔄 Deleted {deleted_phones} associated phone numbers")
                
                # Delete all records from whatsapp_business_accounts
                delete_result = connection.execute(text("DELETE FROM whatsapp_business_accounts"))
                deleted_records = delete_result.rowcount
                
                # Commit the transaction
                trans.commit()
                
                print(f"✅ Successfully deleted {deleted_records} records from whatsapp_business_accounts table")
                print(f"✅ Successfully deleted {deleted_phones} associated phone numbers")
                
                # Verify deletion
                verify_result = connection.execute(text("SELECT COUNT(*) FROM whatsapp_business_accounts"))
                remaining_count = verify_result.fetchone()[0]
                
                if remaining_count == 0:
                    print("✅ Table is now empty - operation completed successfully")
                    return True
                else:
                    print(f"⚠️ Warning: {remaining_count} records still remain in table")
                    return False
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Error during deletion: {str(e)}")
                return False
        
    except Exception as e:
        print(f"❌ Database connection error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🗑️ WhatsApp Business Accounts Table Cleanup")
    print("=" * 50)
    print("This will remove ALL data from the whatsapp_business_accounts table.")
    print("⚠️  WARNING: This operation cannot be undone!")
    print()
    
    if clear_waba_table():
        print("✅ Table cleared successfully")
        sys.exit(0)
    else:
        print("❌ Operation failed")
        sys.exit(1)
