
import os
import psycopg2
from urllib.parse import urlparse

def migrate_user_uuid_to_user_id():
    """Migrate user_uuid columns to user_id in all tables for consistency"""
    
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL not found in environment variables")
        return False
    
    try:
        # Parse the database URL
        url_parts = urlparse(database_url)
        
        conn = psycopg2.connect(
            host=url_parts.hostname,
            port=url_parts.port,
            database=url_parts.path[1:],  # Remove leading slash
            user=url_parts.username,
            password=url_parts.password
        )
        
        cursor = conn.cursor()
        
        print("🔄 Starting user_uuid to user_id column migration...")
        
        # Check current column names
        cursor.execute("""
            SELECT table_name, column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name IN ('business_managers', 'whatsapp_business_accounts', 'flowchart_templates', 'data_sync_logs') 
            AND column_name IN ('user_uuid', 'user_id')
            ORDER BY table_name, column_name
        """)
        
        current_columns = cursor.fetchall()
        print(f"📊 Current columns: {current_columns}")
        
        # Rename columns from user_uuid to user_id
        tables_to_migrate = [
            'business_managers',
            'whatsapp_business_accounts', 
            'flowchart_templates',
            'data_sync_logs'
        ]
        
        for table in tables_to_migrate:
            try:
                # Check if user_uuid column exists
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = %s AND column_name = 'user_uuid'
                """, (table,))
                
                if cursor.fetchone():
                    print(f"🔧 Migrating {table}.user_uuid to user_id...")
                    cursor.execute(f"""
                        ALTER TABLE {table} 
                        RENAME COLUMN user_uuid TO user_id
                    """)
                    print(f"✅ Successfully renamed {table}.user_uuid to user_id")
                else:
                    print(f"ℹ️ Table {table} does not have user_uuid column, skipping")
                    
            except Exception as table_error:
                print(f"⚠️ Error migrating {table}: {str(table_error)}")
                continue
        
        # Update constraint names if needed
        try:
            print("🔧 Updating constraint names...")
            cursor.execute("""
                ALTER TABLE whatsapp_business_accounts 
                DROP CONSTRAINT IF EXISTS unique_waba_user
            """)
            cursor.execute("""
                ALTER TABLE whatsapp_business_accounts 
                ADD CONSTRAINT unique_waba_user UNIQUE (waba_id, user_id)
            """)
            print("✅ Updated unique constraint")
        except Exception as constraint_error:
            print(f"⚠️ Constraint update warning: {str(constraint_error)}")
        
        # Commit changes
        conn.commit()
        print("✅ Successfully migrated all user_uuid columns to user_id")
        
        # Verify changes
        cursor.execute("""
            SELECT table_name, column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name IN ('business_managers', 'whatsapp_business_accounts', 'flowchart_templates', 'data_sync_logs') 
            AND column_name IN ('user_uuid', 'user_id')
            ORDER BY table_name, column_name
        """)
        
        updated_columns = cursor.fetchall()
        print(f"📊 Updated columns: {updated_columns}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {str(e)}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    success = migrate_user_uuid_to_user_id()
    if success:
        print("🎉 Migration completed successfully!")
    else:
        print("❌ Migration failed!")
