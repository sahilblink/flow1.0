
#!/usr/bin/env python3
"""
Add first_name and last_name columns to user_details table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_name_columns():
    """Add first_name and last_name columns to user_details table"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        print(f"🔗 Connecting to database...")
        engine = create_engine(database_url)
        
        print("🔄 Adding first_name and last_name columns to user_details table...")
        
        # Add first_name and last_name columns
        add_columns_sql = """
        ALTER TABLE user_details 
        ADD COLUMN IF NOT EXISTS first_name VARCHAR(100),
        ADD COLUMN IF NOT EXISTS last_name VARCHAR(100);
        """
        
        with engine.connect() as connection:
            # Add the columns
            connection.execute(text(add_columns_sql))
            print("✅ first_name and last_name columns added successfully!")
            
            connection.commit()
        
        # Verify the columns were added
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'user_details' AND column_name IN ('first_name', 'last_name')
        ORDER BY column_name;
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            columns_info = result.fetchall()
            
            if columns_info:
                print(f"\n📋 Name columns details:")
                for col in columns_info:
                    print(f"   • Name: {col[0]}")
                    print(f"   • Type: {col[1]}")
                    print(f"   • Nullable: {col[2]}")
                    print(f"   • Default: {col[3] or 'NULL'}")
                    print()
            else:
                print("❌ Name columns not found after creation")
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
            
            print(f"📋 All columns in user_details table:")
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
        print(f"❌ Error adding name columns: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_name_columns()
    if success:
        print("\n🎉 Migration completed successfully!")
        print("💡 The first_name and last_name columns have been added to user_details table")
        print("🔄 You can now restart the application")
        sys.exit(0)
    else:
        print("\n💥 Migration failed!")
        sys.exit(1)
