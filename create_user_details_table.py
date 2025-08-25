
#!/usr/bin/env python3
"""
Database migration script to create user_details table for multi-user authentication
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_user_details_table():
    """Create the user_details table with UUID primary key"""
    try:
        # Get database URL from environment
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        # Create engine
        engine = create_engine(database_url)
        
        print("🔄 Creating user_details table...")
        
        # Create the table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS user_details (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Create index on email for faster lookups
        CREATE INDEX IF NOT EXISTS idx_user_details_email ON user_details(email);
        """
        
        with engine.connect() as connection:
            connection.execute(text(create_table_sql))
            connection.commit()
        
        print("✅ user_details table created successfully!")
        
        # Verify table creation
        verify_sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns 
        WHERE table_name = 'user_details'
        ORDER BY ordinal_position;
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(verify_sql))
            columns = result.fetchall()
            
            if columns:
                print(f"\n📋 user_details table has {len(columns)} columns:")
                print("-" * 60)
                for col in columns:
                    col_name = col[0]
                    col_type = col[1]
                    nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                    default = f" DEFAULT: {col[3][:50]}..." if col[3] and len(str(col[3])) > 50 else f" DEFAULT: {col[3]}" if col[3] else ""
                    print(f"   • {col_name:<15} | {col_type:<25} | {nullable}{default}")
            else:
                print("❌ user_details table not found after creation")
                return False
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error creating user_details table: {str(e)}")
        return False

if __name__ == "__main__":
    success = create_user_details_table()
    if success:
        print("\n🎉 Migration completed successfully!")
        sys.exit(0)
    else:
        print("\n💥 Migration failed!")
        sys.exit(1)
