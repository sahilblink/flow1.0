
#!/usr/bin/env python3
"""
Add phone_number column to user_details table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_phone_number_column():
    """Add phone_number column to user_details table"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        print(f"🔗 Connecting to database...")
        engine = create_engine(database_url)
        
        print("🔄 Adding phone_number column to user_details table...")
        
        # Add phone_number column
        add_column_sql = """
        ALTER TABLE user_details 
        ADD COLUMN IF NOT EXISTS phone_number VARCHAR(20);
        """
        
        with engine.connect() as connection:
            # Add the column
            connection.execute(text(add_column_sql))
            print("✅ phone_number column added successfully!")
            
            connection.commit()
        
        # Verify the column was added
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'user_details' AND column_name = 'phone_number';
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            column_info = result.fetchone()
            
            if column_info:
                print(f"\n📋 phone_number column details:")
                print(f"   • Name: {column_info[0]}")
                print(f"   • Type: {column_info[1]}")
                print(f"   • Nullable: {column_info[2]}")
                print(f"   • Default: {column_info[3] or 'NULL'}")
            else:
                print("❌ phone_number column not found after creation")
                return False
        
        # Show all columns in user_details table
        all_columns_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'user_details'
        ORDER BY ordinal_position;
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(all_columns_sql))
            columns = result.fetchall()
            
            print(f"\n📋 All columns in user_details table:")
            print("-" * 70)
            for col in columns:
                col_name = col[0]
                col_type = col[1]
                nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                default = f" DEFAULT: {col[3]}" if col[3] else ""
                print(f"   • {col_name:<15} | {col_type:<25} | {nullable}{default}")
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error adding phone_number column: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_phone_number_column()
    if success:
        print("\n🎉 Migration completed successfully!")
        print("💡 The phone_number column has been added to user_details table")
        print("🔄 You can now restart the application")
        sys.exit(0)
    else:
        print("\n💥 Migration failed!")
        sys.exit(1)
