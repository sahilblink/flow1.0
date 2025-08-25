
#!/usr/bin/env python3
"""
Database migration script to add waba_id column to user_sessions table
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def add_waba_id_to_user_sessions():
    """Add waba_id column to user_sessions table"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
        engine = create_engine(database_url)
        
        print("🔄 Starting migration to add waba_id column to user_sessions...")
        print(f"📊 Database URL: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # SQL command to add waba_id column
        migration_command = "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS waba_id VARCHAR(100);"
        
        with engine.connect() as connection:
            try:
                print("🔄 Adding waba_id column to user_sessions...")
                connection.execute(text(migration_command))
                connection.commit()
                print("✅ Column added successfully")
            except Exception as e:
                print(f"⚠️ Migration warning: {str(e)}")
        
        # Verify the new column exists
        print("\n🔍 Verifying user_sessions table structure...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'user_sessions' 
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            
            print(f"✅ Table now has {len(columns)} columns:")
            for col in columns:
                nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                print(f"   • {col[0]:<25} | {col[1]:<20} | {nullable}")
            
            # Check specifically for waba_id column
            column_names = [col[0] for col in columns]
            
            if 'waba_id' in column_names:
                print(f"\n🎉 Migration completed successfully! waba_id column is present.")
                return True
            else:
                print(f"\n❌ Migration failed - waba_id column is missing.")
                return False
                
        engine.dispose()
        
    except SQLAlchemyError as e:
        print(f"❌ Database error during migration: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error during migration: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_waba_id_to_user_sessions()
    sys.exit(0 if success else 1)
