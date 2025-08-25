
#!/usr/bin/env python3
"""
Database migration script to add missing columns to whatsapp_business_accounts table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def migrate_database():
    """Add missing columns to whatsapp_business_accounts table"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
        engine = create_engine(database_url)
        
        print("🔄 Starting database migration...")
        print(f"📊 Database URL: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # SQL commands to add missing columns
        migration_commands = [
            "ALTER TABLE whatsapp_business_accounts ADD COLUMN IF NOT EXISTS phone_number VARCHAR(20);",
            "ALTER TABLE whatsapp_business_accounts ADD COLUMN IF NOT EXISTS phone_number_id VARCHAR(100);", 
            "ALTER TABLE whatsapp_business_accounts ADD COLUMN IF NOT EXISTS access_token TEXT;",
            "ALTER TABLE whatsapp_business_accounts ADD COLUMN IF NOT EXISTS business_name VARCHAR(255);"
        ]
        
        with engine.connect() as connection:
            # Execute each migration command
            for i, command in enumerate(migration_commands, 1):
                try:
                    print(f"🔄 Executing migration {i}/4...")
                    connection.execute(text(command))
                    connection.commit()
                    print(f"✅ Migration {i}/4 completed")
                except Exception as e:
                    print(f"⚠️ Migration {i}/4 warning: {str(e)}")
                    # Continue with other migrations even if one fails
        
        # Verify the new columns exist
        print("\n🔍 Verifying new columns...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'whatsapp_business_accounts' 
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            
            print(f"✅ Table now has {len(columns)} columns:")
            for col in columns:
                nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                print(f"   • {col[0]:<25} | {col[1]:<20} | {nullable}")
            
            # Check specifically for new columns
            column_names = [col[0] for col in columns]
            new_columns = ['phone_number', 'phone_number_id', 'access_token', 'business_name']
            
            print(f"\n🎯 New columns status:")
            all_present = True
            for col in new_columns:
                status = "✅ EXISTS" if col in column_names else "❌ MISSING"
                print(f"   {col:<20} {status}")
                if col not in column_names:
                    all_present = False
            
            if all_present:
                print(f"\n🎉 Migration completed successfully! All new columns are present.")
            else:
                print(f"\n❌ Migration incomplete - some columns are still missing.")
                
        engine.dispose()
        return all_present
        
    except SQLAlchemyError as e:
        print(f"❌ Database error during migration: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during migration: {str(e)}")
        return False

if __name__ == "__main__":
    success = migrate_database()
    sys.exit(0 if success else 1)
