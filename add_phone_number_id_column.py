
#!/usr/bin/env python3
"""
Add phone_number_id column to phone_numbers table for Meta API phone number ID
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_phone_number_id_column():
    """Add phone_number_id column to phone_numbers table"""
    try:
        # Get database URL
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        print(f"🔗 Connecting to database...")
        engine = create_engine(database_url)
        
        print("🔄 Adding phone_number_id column to phone_numbers table...")
        
        # Add phone_number_id column
        add_column_sql = """
        ALTER TABLE phone_numbers 
        ADD COLUMN IF NOT EXISTS phone_number_id VARCHAR(100);
        """
        
        with engine.connect() as connection:
            # Add the column
            connection.execute(text(add_column_sql))
            print("✅ phone_number_id column added successfully!")
            
            # Populate phone_number_id with existing id values for backward compatibility
            populate_sql = """
            UPDATE phone_numbers 
            SET phone_number_id = id 
            WHERE phone_number_id IS NULL;
            """
            
            result = connection.execute(text(populate_sql))
            rows_updated = result.rowcount
            print(f"✅ Updated {rows_updated} phone numbers with phone_number_id")
            
            connection.commit()
        
        # Verify the column was added and populated
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'phone_numbers' AND column_name = 'phone_number_id';
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            column_info = result.fetchone()
            
            if column_info:
                print(f"\n📋 phone_number_id column details:")
                print(f"   • Name: {column_info[0]}")
                print(f"   • Type: {column_info[1]}")
                print(f"   • Nullable: {column_info[2]}")
                print(f"   • Default: {column_info[3] or 'NULL'}")
            else:
                print("❌ phone_number_id column not found after creation")
                return False
        
        # Show sample data
        sample_sql = """
        SELECT id, phone_number_id, display_phone_number, waba_id 
        FROM phone_numbers 
        LIMIT 5;
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(sample_sql))
            rows = result.fetchall()
            
            if rows:
                print(f"\n📋 Sample phone_numbers data:")
                for row in rows:
                    print(f"   • ID: {row[0]}, Phone Number ID: {row[1]}, Display: {row[2]}, WABA: {row[3]}")
            else:
                print(f"\n📋 No phone_numbers data found")
        
        print(f"\n✅ phone_number_id column added and populated successfully!")
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error adding phone_number_id column: {str(e)}")
        return False

if __name__ == "__main__":
    print("🗄️ === DATABASE MIGRATION: ADD PHONE_NUMBER_ID COLUMN ===")
    success = add_phone_number_id_column()
    print("=" * 65)
    
    if success:
        print("✅ Migration completed successfully!")
        print("💡 The phone_number_id column has been added to phone_numbers table")
        print("🔄 You can now restart the application")
    else:
        print("❌ Migration failed. Please check the error message above")
