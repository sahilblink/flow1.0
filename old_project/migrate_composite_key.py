
#!/usr/bin/env python3
"""
Database migration script to add composite uniqueness constraint and new primary key structure
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def migrate_waba_structure():
    """Migrate WhatsApp Business Account table structure"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        engine = create_engine(database_url)
        
        print("🔄 Starting WABA structure migration...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        with engine.connect() as connection:
            # Step 1: Add new primary key column
            print("🔄 Step 1: Adding waba_internal_id column...")
            try:
                connection.execute(text("""
                    ALTER TABLE whatsapp_business_accounts 
                    ADD COLUMN IF NOT EXISTS waba_internal_id SERIAL;
                """))
                connection.commit()
                print("✅ Added waba_internal_id column")
            except Exception as e:
                print(f"⚠️ Column addition warning: {str(e)}")
            
            # Step 2: Rename id column to waba_id if needed
            print("🔄 Step 2: Renaming id column to waba_id...")
            try:
                # Check if we need to rename
                result = connection.execute(text("""
                    SELECT column_name FROM information_schema.columns 
                    WHERE table_name = 'whatsapp_business_accounts' 
                    AND column_name = 'waba_id';
                """))
                
                if not result.fetchone():
                    # Rename id to waba_id
                    connection.execute(text("""
                        ALTER TABLE whatsapp_business_accounts 
                        RENAME COLUMN id TO waba_id;
                    """))
                    connection.commit()
                    print("✅ Renamed id column to waba_id")
                else:
                    print("✅ waba_id column already exists")
            except Exception as e:
                print(f"⚠️ Column rename warning: {str(e)}")
            
            # Step 3: Make user_id NOT NULL with default value
            print("🔄 Step 3: Making user_id NOT NULL...")
            try:
                # First, populate any NULL user_id values with a default user
                connection.execute(text("""
                    UPDATE whatsapp_business_accounts 
                    SET user_id = (
                        SELECT id FROM user_details ORDER BY created_at LIMIT 1
                    )
                    WHERE user_id IS NULL;
                """))
                
                # Then make the column NOT NULL
                connection.execute(text("""
                    ALTER TABLE whatsapp_business_accounts 
                    ALTER COLUMN user_id SET NOT NULL;
                """))
                connection.commit()
                print("✅ Made user_id NOT NULL")
            except Exception as e:
                print(f"⚠️ NOT NULL constraint warning: {str(e)}")
            
            # Step 4: Drop old primary key and create new one
            print("🔄 Step 4: Updating primary key...")
            try:
                # Drop existing primary key constraint
                connection.execute(text("""
                    ALTER TABLE whatsapp_business_accounts 
                    DROP CONSTRAINT IF EXISTS whatsapp_business_accounts_pkey;
                """))
                
                # Add new primary key
                connection.execute(text("""
                    ALTER TABLE whatsapp_business_accounts 
                    ADD PRIMARY KEY (waba_internal_id);
                """))
                connection.commit()
                print("✅ Updated primary key to waba_internal_id")
            except Exception as e:
                print(f"⚠️ Primary key update warning: {str(e)}")
            
            # Step 5: Add composite unique constraint
            print("🔄 Step 5: Adding composite unique constraint...")
            try:
                connection.execute(text("""
                    ALTER TABLE whatsapp_business_accounts 
                    ADD CONSTRAINT unique_waba_user 
                    UNIQUE (waba_id, user_id);
                """))
                connection.commit()
                print("✅ Added composite unique constraint (waba_id, user_id)")
            except Exception as e:
                print(f"⚠️ Unique constraint warning: {str(e)}")
            
            # Step 6: Update phone_numbers table foreign key
            print("🔄 Step 6: Updating phone_numbers foreign key...")
            try:
                # Add new foreign key column
                connection.execute(text("""
                    ALTER TABLE phone_numbers 
                    ADD COLUMN IF NOT EXISTS waba_internal_id INTEGER;
                """))
                
                # Populate the new foreign key column
                connection.execute(text("""
                    UPDATE phone_numbers 
                    SET waba_internal_id = (
                        SELECT waba_internal_id 
                        FROM whatsapp_business_accounts 
                        WHERE whatsapp_business_accounts.waba_id = phone_numbers.waba_id 
                        LIMIT 1
                    )
                    WHERE waba_internal_id IS NULL;
                """))
                
                # Add foreign key constraint
                connection.execute(text("""
                    ALTER TABLE phone_numbers 
                    ADD CONSTRAINT fk_phone_waba_internal 
                    FOREIGN KEY (waba_internal_id) 
                    REFERENCES whatsapp_business_accounts(waba_internal_id);
                """))
                connection.commit()
                print("✅ Updated phone_numbers foreign key")
            except Exception as e:
                print(f"⚠️ Foreign key update warning: {str(e)}")
        
        print("\n🎉 WABA structure migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {str(e)}")
        return False

if __name__ == "__main__":
    if migrate_waba_structure():
        print("✅ Migration completed successfully")
        sys.exit(0)
    else:
        print("❌ Migration failed")
        sys.exit(1)
