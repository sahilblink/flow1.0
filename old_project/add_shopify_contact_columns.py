
#!/usr/bin/env python3
"""
DEPRECATED: This migration script is no longer needed.
The WhatsApp opt-in columns have been removed from the system.

DO NOT RUN THIS SCRIPT - it will add columns that are no longer used.

Previously added Shopify abandoned cart columns to contacts table:
- shop_domain (string, nullable) - REMOVED
- whatsapp_opt_in (boolean, default false, not null) - REMOVED
- opt_in_at (datetime, nullable) - REMOVED
- opt_in_source (string, nullable) - REMOVED
- opt_in_text_version (string, nullable) - REMOVED
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from sqlalchemy import text

def add_shopify_contact_columns():
    """Add Shopify abandoned cart columns to contacts table"""
    try:
        with app.app_context():
            print("🔍 ADDING SHOPIFY COLUMNS TO CONTACTS TABLE")
            print("=" * 55)
            
            # Check if contacts table exists
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            if 'contacts' not in existing_tables:
                print("❌ contacts table does not exist")
                return False
            
            # Check current columns
            columns = inspector.get_columns('contacts')
            column_names = [col['name'] for col in columns]
            
            print(f"📋 Current contacts table columns: {column_names}")
            
            # Define the new columns to add
            new_columns = [
                'shop_domain',
                'whatsapp_opt_in', 
                'opt_in_at',
                'opt_in_source',
                'opt_in_text_version'
            ]
            
            # Check which columns already exist
            columns_to_add = [col for col in new_columns if col not in column_names]
            
            if not columns_to_add:
                print("✅ All Shopify columns already exist")
                return True
            
            print(f"🔧 Adding columns: {columns_to_add}")
            
            try:
                # Add shop_domain column (string, nullable)
                if 'shop_domain' in columns_to_add:
                    print("🔧 Adding shop_domain column...")
                    db.session.execute(text(
                        "ALTER TABLE contacts ADD COLUMN shop_domain VARCHAR(255)"
                    ))
                    print("✅ Added shop_domain column")
                
                # Add whatsapp_opt_in column (boolean, default false, not null)
                if 'whatsapp_opt_in' in columns_to_add:
                    print("🔧 Adding whatsapp_opt_in column...")
                    db.session.execute(text(
                        "ALTER TABLE contacts ADD COLUMN whatsapp_opt_in BOOLEAN NOT NULL DEFAULT FALSE"
                    ))
                    print("✅ Added whatsapp_opt_in column")
                
                # Add opt_in_at column (datetime, nullable)
                if 'opt_in_at' in columns_to_add:
                    print("🔧 Adding opt_in_at column...")
                    db.session.execute(text(
                        "ALTER TABLE contacts ADD COLUMN opt_in_at TIMESTAMP"
                    ))
                    print("✅ Added opt_in_at column")
                
                # Add opt_in_source column (string, nullable)
                if 'opt_in_source' in columns_to_add:
                    print("🔧 Adding opt_in_source column...")
                    db.session.execute(text(
                        "ALTER TABLE contacts ADD COLUMN opt_in_source VARCHAR(255)"
                    ))
                    print("✅ Added opt_in_source column")
                
                # Add opt_in_text_version column (string, nullable)
                if 'opt_in_text_version' in columns_to_add:
                    print("🔧 Adding opt_in_text_version column...")
                    db.session.execute(text(
                        "ALTER TABLE contacts ADD COLUMN opt_in_text_version VARCHAR(255)"
                    ))
                    print("✅ Added opt_in_text_version column")
                
                db.session.commit()
                print("✅ Successfully added all Shopify columns")
                
            except Exception as alter_error:
                print(f"❌ Error adding columns: {str(alter_error)}")
                db.session.rollback()
                return False
            
            # Force a fresh database inspection by creating a new inspector
            db.session.close()  # Close current session
            fresh_inspector = db.inspect(db.engine)
            
            # Verify the changes with fresh inspection
            updated_columns = fresh_inspector.get_columns('contacts')
            updated_column_names = [col['name'] for col in updated_columns]
            
            print(f"📋 Updated contacts table columns: {updated_column_names}")
            
            # Check if all new columns were added
            all_added = all(col in updated_column_names for col in new_columns)
            
            if all_added:
                print("🎉 SUCCESS! All Shopify columns added to contacts table")
                
                # Show column details
                print("\n📊 New column details:")
                for col in updated_columns:
                    if col['name'] in new_columns:
                        nullable = "NULL" if col.get('nullable', True) else "NOT NULL"
                        default = f" DEFAULT {col.get('default', 'None')}" if col.get('default') else ""
                        print(f"   • {col['name']:<20} | {col['type']:<15} | {nullable}{default}")
                
                return True
            else:
                missing = [col for col in new_columns if col not in updated_column_names]
                print(f"❌ FAILURE! Missing columns: {missing}")
                print("🔍 Let's check what actually happened...")
                
                # Try direct SQL query to verify columns exist
                try:
                    result = db.session.execute(text("""
                        SELECT column_name, data_type, is_nullable, column_default
                        FROM information_schema.columns 
                        WHERE table_name = 'contacts' 
                        ORDER BY ordinal_position
                    """))
                    
                    actual_columns = result.fetchall()
                    print(f"\n📋 Direct SQL query shows {len(actual_columns)} columns:")
                    for col in actual_columns:
                        print(f"   • {col[0]:<25} | {col[1]:<15} | {'NULL' if col[2] == 'YES' else 'NOT NULL'}")
                    
                    # Check if our new columns are actually there
                    actual_column_names = [col[0] for col in actual_columns]
                    actually_missing = [col for col in new_columns if col not in actual_column_names]
                    
                    if not actually_missing:
                        print("✅ All columns actually exist! Inspector cache issue resolved.")
                        return True
                    else:
                        print(f"❌ Columns truly missing: {actually_missing}")
                        return False
                        
                except Exception as verify_error:
                    print(f"❌ Could not verify with direct SQL: {str(verify_error)}")
                    return False
            
    except Exception as e:
        print(f"❌ Error during migration: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("❌ DEPRECATED: This migration script is no longer needed.")
    print("❌ The WhatsApp opt-in columns have been removed from the system.")
    print("❌ DO NOT RUN THIS SCRIPT - it will add columns that are no longer used.")
    exit(1)
