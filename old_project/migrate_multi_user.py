
#!/usr/bin/env python3
"""
Database migration script to add user_id columns and foreign keys for multi-user support
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def migrate_multi_user_support():
    """Add user_id columns and foreign keys for multi-user support"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print("🔄 Starting multi-user migration...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        migration_commands = [
            # Add user_id column to whatsapp_business_accounts
            "ALTER TABLE whatsapp_business_accounts ADD COLUMN IF NOT EXISTS user_id UUID;",
            
            # Add user_id column to flowchart_templates  
            "ALTER TABLE flowchart_templates ADD COLUMN IF NOT EXISTS user_id UUID;",
            
            # Add foreign key constraints (will be added after populating data)
            # We'll add these in a separate step to avoid constraint violations
        ]
        
        with engine.connect() as connection:
            for i, command in enumerate(migration_commands, 1):
                try:
                    print(f"🔄 Executing migration {i}/{len(migration_commands)}...")
                    connection.execute(text(command))
                    connection.commit()
                    print(f"✅ Migration {i}/{len(migration_commands)} completed")
                except Exception as e:
                    print(f"⚠️ Migration {i}/{len(migration_commands)} warning: {str(e)}")
        
        # Verify columns were added
        print("\n🔍 Verifying whatsapp_business_accounts table structure...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'whatsapp_business_accounts' 
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            user_id_found = any(col[0] == 'user_id' for col in columns)
            
            if user_id_found:
                print("✅ user_id column added to whatsapp_business_accounts")
            else:
                print("❌ user_id column NOT found in whatsapp_business_accounts")
                return False
        
        print("\n🔍 Verifying flowchart_templates table structure...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'flowchart_templates' 
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            user_id_found = any(col[0] == 'user_id' for col in columns)
            
            if user_id_found:
                print("✅ user_id column added to flowchart_templates")
            else:
                print("❌ user_id column NOT found in flowchart_templates")
                return False
        
        engine.dispose()
        return True
        
    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error in multi-user migration: {str(e)}")
        return False

def populate_existing_user_ids():
    """Populate user_id for existing records with a default user"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        engine = create_engine(database_url)
        
        print("\n🔄 Populating existing records with default user_id...")
        
        with engine.connect() as connection:
            # Get the first user from user_details table
            result = connection.execute(text("SELECT id FROM user_details ORDER BY created_at LIMIT 1"))
            user_row = result.fetchone()
            
            if not user_row:
                print("⚠️ No users found in user_details table. Creating a default user...")
                # Create a default user
                connection.execute(text("""
                    INSERT INTO user_details (email, password_hash) 
                    VALUES ('admin@blink.ai', '$2b$12$placeholder.hash.for.migration')
                """))
                connection.commit()
                
                # Get the newly created user
                result = connection.execute(text("SELECT id FROM user_details ORDER BY created_at LIMIT 1"))
                user_row = result.fetchone()
            
            default_user_id = user_row[0]
            print(f"✅ Using default user_id: {default_user_id}")
            
            # Update whatsapp_business_accounts
            waba_result = connection.execute(text("""
                UPDATE whatsapp_business_accounts 
                SET user_id = :user_id 
                WHERE user_id IS NULL
            """), {"user_id": default_user_id})
            connection.commit()
            print(f"✅ Updated {waba_result.rowcount} WABA records with user_id")
            
            # Update flowchart_templates
            flowchart_result = connection.execute(text("""
                UPDATE flowchart_templates 
                SET user_id = :user_id 
                WHERE user_id IS NULL
            """), {"user_id": default_user_id})
            connection.commit()
            print(f"✅ Updated {flowchart_result.rowcount} flowchart records with user_id")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Error populating user_ids: {str(e)}")
        return False

def add_foreign_key_constraints():
    """Add foreign key constraints after data is populated"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        engine = create_engine(database_url)
        
        print("\n🔄 Adding foreign key constraints...")
        
        constraint_commands = [
            # Add foreign key for whatsapp_business_accounts
            """ALTER TABLE whatsapp_business_accounts 
               ADD CONSTRAINT IF NOT EXISTS fk_waba_user_id 
               FOREIGN KEY (user_id) REFERENCES user_details(id) ON DELETE CASCADE;""",
            
            # Add foreign key for flowchart_templates
            """ALTER TABLE flowchart_templates 
               ADD CONSTRAINT IF NOT EXISTS fk_flowchart_user_id 
               FOREIGN KEY (user_id) REFERENCES user_details(id) ON DELETE CASCADE;"""
        ]
        
        with engine.connect() as connection:
            for i, command in enumerate(constraint_commands, 1):
                try:
                    print(f"🔄 Adding constraint {i}/{len(constraint_commands)}...")
                    connection.execute(text(command))
                    connection.commit()
                    print(f"✅ Constraint {i}/{len(constraint_commands)} added")
                except Exception as e:
                    print(f"⚠️ Constraint {i}/{len(constraint_commands)} warning: {str(e)}")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Error adding foreign key constraints: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Starting multi-user database migration...")
    
    # Step 1: Add columns
    if not migrate_multi_user_support():
        print("💥 Migration failed at step 1!")
        sys.exit(1)
    
    # Step 2: Populate existing data
    if not populate_existing_user_ids():
        print("💥 Migration failed at step 2!")
        sys.exit(1)
    
    # Step 3: Add foreign key constraints
    if not add_foreign_key_constraints():
        print("💥 Migration failed at step 3!")
        sys.exit(1)
    
    print("\n🎉 Multi-user migration completed successfully!")
    sys.exit(0)
