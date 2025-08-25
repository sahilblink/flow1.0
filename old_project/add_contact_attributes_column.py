
#!/usr/bin/env python3
"""
Add attributes JSON column to contacts table
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from sqlalchemy import text

def add_contact_attributes_column():
    """Add attributes JSON column to contacts table"""
    try:
        with app.app_context():
            print("🔍 ADDING ATTRIBUTES COLUMN TO CONTACTS TABLE")
            print("=" * 55)
            
            # Check if contacts table exists
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            if 'contacts' not in existing_tables:
                print("❌ contacts table does not exist")
                return False
            
            # Check if attributes column already exists
            columns = inspector.get_columns('contacts')
            column_names = [col['name'] for col in columns]
            
            print(f"📋 Current contacts table columns: {column_names}")
            
            if 'attributes' in column_names:
                print("✅ attributes column already exists")
                return True
            
            # Add attributes column
            print("🔧 Adding attributes JSON column...")
            
            try:
                # Add the attributes column as JSON/JSONB
                db.session.execute(text(
                    "ALTER TABLE contacts ADD COLUMN attributes JSON"
                ))
                db.session.commit()
                print("✅ Successfully added attributes column")
                
                # Also increase phone_number column length for country codes
                print("🔧 Updating phone_number column length...")
                db.session.execute(text(
                    "ALTER TABLE contacts ALTER COLUMN phone_number TYPE VARCHAR(30)"
                ))
                db.session.commit()
                print("✅ Successfully updated phone_number column length")
                
            except Exception as alter_error:
                print(f"❌ Error adding attributes column: {str(alter_error)}")
                db.session.rollback()
                return False
            
            # Verify the changes
            updated_columns = inspector.get_columns('contacts')
            updated_column_names = [col['name'] for col in updated_columns]
            
            print(f"📋 Updated contacts table columns: {updated_column_names}")
            
            if 'attributes' in updated_column_names:
                print("🎉 SUCCESS! attributes column added to contacts table")
                return True
            else:
                print("❌ FAILURE! attributes column was not added")
                return False
            
    except Exception as e:
        print(f"❌ Error during migration: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = add_contact_attributes_column()
    if success:
        print("✅ Migration completed successfully!")
    else:
        print("❌ Migration failed!")
