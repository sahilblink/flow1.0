
#!/usr/bin/env python3
"""
Add status column to user_details table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_status_column():
    """Add status column to user_details table with default value 'unverified'"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        print(f"🔗 Connecting to database...")
        engine = create_engine(database_url)
        
        print("🔄 Adding status column to user_details table...")
        
        # Add status column with default value
        add_column_sql = """
        ALTER TABLE user_details 
        ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'unverified';
        """
        
        # Update existing users to have unverified status if they don't have one
        update_existing_sql = """
        UPDATE user_details 
        SET status = 'unverified' 
        WHERE status IS NULL OR status = '';
        """
        
        with engine.connect() as connection:
            # Add the column
            connection.execute(text(add_column_sql))
            print("✅ Status column added successfully!")
            
            # Update existing records
            result = connection.execute(text(update_existing_sql))
            updated_rows = result.rowcount
            print(f"✅ Updated {updated_rows} existing user records with 'unverified' status")
            
            connection.commit()
        
        # Verify the column was added
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'user_details' AND column_name = 'status';
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            column_info = result.fetchone()
            
            if column_info:
                print(f"\n📋 Status column details:")
                print(f"   • Name: {column_info[0]}")
                print(f"   • Type: {column_info[1]}")
                print(f"   • Nullable: {column_info[2]}")
                print(f"   • Default: {column_info[3]}")
            else:
                print("❌ Status column not found after creation")
                return False
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error adding status column: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_status_column()
    if success:
        print("\n🎉 Migration completed successfully!")
        print("💡 The status column has been added with default value 'unverified'")
        print("🔄 You can now restart the application")
        sys.exit(0)
    else:
        print("\n💥 Migration failed!")
        sys.exit(1)
