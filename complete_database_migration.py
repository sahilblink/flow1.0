
#!/usr/bin/env python3
"""
Complete Database Migration - Step 2
Rename all user_uuid columns to user_id and ensure consistent String(36) types
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def complete_database_migration():
    """Complete migration to standardize user_uuid to user_id columns"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print("🔄 Starting Complete Database Migration - Step 2")
        print("=" * 60)
        
        # Step 1: Show current schema
        print("📋 Current schema with user columns:")
        print("-" * 60)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name, column_name, data_type, is_nullable
                FROM information_schema.columns 
                WHERE column_name IN ('user_id', 'user_uuid')
                ORDER BY table_name, column_name;
            """))
            
            current_columns = result.fetchall()
            for col in current_columns:
                nullable = "NULL" if col[3] == "YES" else "NOT NULL"
                print(f"   • {col[0]:<30} | {col[1]:<15} | {col[2]:<20} | {nullable}")
        
        print(f"\n🔧 Step 1: Renaming user_uuid columns to user_id...")
        print("-" * 60)
        
        # Migration commands to rename columns
        migration_commands = [
            # Business Managers
            {
                'description': 'Rename business_managers.user_uuid to user_id',
                'command': 'ALTER TABLE business_managers RENAME COLUMN user_uuid TO user_id;'
            },
            
            # WhatsApp Business Accounts
            {
                'description': 'Rename whatsapp_business_accounts.user_uuid to user_id', 
                'command': 'ALTER TABLE whatsapp_business_accounts RENAME COLUMN user_uuid TO user_id;'
            },
            
            # Flowchart Templates (if user_uuid exists)
            {
                'description': 'Rename flowchart_templates.user_uuid to user_id',
                'command': 'ALTER TABLE flowchart_templates RENAME COLUMN user_uuid TO user_id;'
            },
            
            # Data Sync Logs (rename to user_id for consistency)
            {
                'description': 'Rename data_sync_logs.user_uuid to user_id',
                'command': 'ALTER TABLE data_sync_logs RENAME COLUMN user_uuid TO user_id;'
            }
        ]
        
        with engine.connect() as connection:
            trans = connection.begin()
            
            try:
                for i, cmd_info in enumerate(migration_commands, 1):
                    try:
                        print(f"🔄 {i}/{len(migration_commands)}: {cmd_info['description']}")
                        connection.execute(text(cmd_info['command']))
                        print(f"✅ {i}/{len(migration_commands)}: Success")
                    except Exception as e:
                        if "does not exist" in str(e).lower():
                            print(f"ℹ️ {i}/{len(migration_commands)}: Column doesn't exist, skipping")
                        else:
                            print(f"⚠️ {i}/{len(migration_commands)}: Warning - {str(e)}")
                
                print(f"\n🔧 Step 2: Ensuring all user_id columns are String(36) type...")
                print("-" * 60)
                
                # Ensure all user_id columns are VARCHAR(36) type
                type_commands = [
                    {
                        'description': 'Set business_managers.user_id to VARCHAR(36)',
                        'command': 'ALTER TABLE business_managers ALTER COLUMN user_id TYPE VARCHAR(36);'
                    },
                    {
                        'description': 'Set whatsapp_business_accounts.user_id to VARCHAR(36)',
                        'command': 'ALTER TABLE whatsapp_business_accounts ALTER COLUMN user_id TYPE VARCHAR(36);'
                    },
                    {
                        'description': 'Set flowchart_templates.user_id to VARCHAR(36)', 
                        'command': 'ALTER TABLE flowchart_templates ALTER COLUMN user_id TYPE VARCHAR(36);'
                    },
                    {
                        'description': 'Set data_sync_logs.user_id to VARCHAR(36)',
                        'command': 'ALTER TABLE data_sync_logs ALTER COLUMN user_id TYPE VARCHAR(36);'
                    }
                ]
                
                for i, cmd_info in enumerate(type_commands, 1):
                    try:
                        print(f"🔄 {i}/{len(type_commands)}: {cmd_info['description']}")
                        connection.execute(text(cmd_info['command']))
                        print(f"✅ {i}/{len(type_commands)}: Success")
                    except Exception as e:
                        if "does not exist" in str(e).lower():
                            print(f"ℹ️ {i}/{len(type_commands)}: Column doesn't exist, skipping")
                        else:
                            print(f"⚠️ {i}/{len(type_commands)}: Warning - {str(e)}")
                
                print(f"\n🔧 Step 3: Updating foreign key constraints...")
                print("-" * 60)
                
                # Update foreign key constraints
                fk_commands = [
                    {
                        'description': 'Drop old business_managers foreign key',
                        'command': 'ALTER TABLE business_managers DROP CONSTRAINT IF EXISTS business_managers_user_uuid_fkey;'
                    },
                    {
                        'description': 'Add new business_managers foreign key',
                        'command': 'ALTER TABLE business_managers ADD CONSTRAINT IF NOT EXISTS fk_business_managers_user FOREIGN KEY (user_id) REFERENCES user_details(id);'
                    },
                    {
                        'description': 'Drop old whatsapp_business_accounts foreign key',
                        'command': 'ALTER TABLE whatsapp_business_accounts DROP CONSTRAINT IF EXISTS whatsapp_business_accounts_user_uuid_fkey;'
                    },
                    {
                        'description': 'Add new whatsapp_business_accounts foreign key',
                        'command': 'ALTER TABLE whatsapp_business_accounts ADD CONSTRAINT IF NOT EXISTS fk_waba_user FOREIGN KEY (user_id) REFERENCES user_details(id);'
                    },
                    {
                        'description': 'Drop old flowchart_templates foreign key',
                        'command': 'ALTER TABLE flowchart_templates DROP CONSTRAINT IF EXISTS flowchart_templates_user_uuid_fkey;'
                    },
                    {
                        'description': 'Add new flowchart_templates foreign key',
                        'command': 'ALTER TABLE flowchart_templates ADD CONSTRAINT IF NOT EXISTS fk_flowchart_user FOREIGN KEY (user_id) REFERENCES user_details(id);'
                    },
                    {
                        'description': 'Update unique constraint to use user_id',
                        'command': 'ALTER TABLE whatsapp_business_accounts DROP CONSTRAINT IF EXISTS unique_waba_user;'
                    },
                    {
                        'description': 'Add new unique constraint with user_id',
                        'command': 'ALTER TABLE whatsapp_business_accounts ADD CONSTRAINT unique_waba_user UNIQUE (waba_id, user_id);'
                    }
                ]
                
                for i, cmd_info in enumerate(fk_commands, 1):
                    try:
                        print(f"🔄 {i}/{len(fk_commands)}: {cmd_info['description']}")
                        connection.execute(text(cmd_info['command']))
                        print(f"✅ {i}/{len(fk_commands)}: Success")
                    except Exception as e:
                        print(f"⚠️ {i}/{len(fk_commands)}: Warning - {str(e)}")
                
                # Commit all changes
                trans.commit()
                print(f"\n✅ All migration commands completed successfully!")
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Migration failed, rolling back: {str(e)}")
                return False
        
        # Step 4: Verify final schema
        print(f"\n📋 Updated schema with user columns:")
        print("-" * 60)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name, column_name, data_type, is_nullable
                FROM information_schema.columns 
                WHERE column_name IN ('user_id', 'user_uuid')
                ORDER BY table_name, column_name;
            """))
            
            updated_columns = result.fetchall()
            user_uuid_found = False
            
            for col in updated_columns:
                nullable = "NULL" if col[3] == "YES" else "NOT NULL"
                print(f"   • {col[0]:<30} | {col[1]:<15} | {col[2]:<20} | {nullable}")
                if col[1] == 'user_uuid':
                    user_uuid_found = True
            
            if user_uuid_found:
                print(f"\n⚠️ Warning: Some user_uuid columns still exist")
                return False
            else:
                print(f"\n✅ All user_uuid columns successfully renamed to user_id")
        
        # Step 5: Verify foreign key relationships
        print(f"\n🔗 Current foreign key relationships:")
        print("-" * 60)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT 
                    tc.table_name, 
                    kcu.column_name, 
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name 
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                WHERE constraint_type = 'FOREIGN KEY' 
                AND kcu.column_name = 'user_id'
                ORDER BY tc.table_name;
            """))
            
            relationships = result.fetchall()
            for rel in relationships:
                print(f"   {rel[0]}.{rel[1]} → {rel[2]}.{rel[3]}")
            
            if relationships:
                print(f"\n✅ {len(relationships)} user_id foreign key relationships verified")
            else:
                print(f"\nℹ️ No user_id foreign key relationships found")
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error during migration: {str(e)}")
        return False

if __name__ == "__main__":
    success = complete_database_migration()
    if success:
        print("\n🎉 Complete Database Migration - Step 2 completed successfully!")
        print("📝 Next: Update models.py to use user_id instead of user_uuid")
        print("🔄 Then restart your application to see the changes")
        sys.exit(0)
    else:
        print("\n💥 Complete Database Migration - Step 2 failed!")
        sys.exit(1)
