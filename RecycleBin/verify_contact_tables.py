
#!/usr/bin/env python3
"""
Verify and create ContactList and Contact tables if they don't exist
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import ContactList, Contact

def verify_and_create_contact_tables():
    """Verify and create contact tables if they don't exist"""
    try:
        with app.app_context():
            print("🔍 CHECKING CONTACT TABLES")
            print("=" * 50)
            
            # Get all table names
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            print(f"📋 Total tables in database: {len(existing_tables)}")
            print(f"📋 Existing tables: {sorted(existing_tables)}")
            print()
            
            # Check for contact tables
            contact_tables_exist = {
                'contact_lists': 'contact_lists' in existing_tables,
                'contacts': 'contacts' in existing_tables
            }
            
            print("🔍 Contact table status:")
            for table_name, exists in contact_tables_exist.items():
                status = "✅ EXISTS" if exists else "❌ MISSING"
                print(f"   {table_name}: {status}")
            
            # Create tables if missing
            missing_tables = [table for table, exists in contact_tables_exist.items() if not exists]
            
            if missing_tables:
                print(f"\n🔧 Creating missing tables: {missing_tables}")
                db.create_all()
                
                # Verify creation
                updated_tables = inspector.get_table_names()
                print(f"✅ Database now has {len(updated_tables)} tables")
                
                # Check contact tables again
                for table_name in ['contact_lists', 'contacts']:
                    if table_name in updated_tables:
                        print(f"✅ {table_name} table created successfully")
                        
                        # Show table structure
                        columns = inspector.get_columns(table_name)
                        print(f"   Columns: {[col['name'] for col in columns]}")
                    else:
                        print(f"❌ {table_name} table still missing")
            else:
                print("✅ All contact tables already exist")
            
            # Test model functionality
            print("\n🧪 Testing ContactList and Contact models...")
            
            try:
                # Test creating a contact list
                test_list = ContactList(
                    name="Test Contact List",
                    user_id="test-user-id"
                )
                db.session.add(test_list)
                db.session.flush()  # Get ID without committing
                
                print(f"✅ ContactList model test passed (ID: {test_list.id})")
                
                # Test creating a contact
                test_contact = Contact(
                    name="Test Contact",
                    phone_number="+1234567890",
                    list_id=test_list.id,
                    user_id="test-user-id"
                )
                db.session.add(test_contact)
                db.session.flush()  # Get ID without committing
                
                print(f"✅ Contact model test passed (ID: {test_contact.id})")
                
                # Rollback test data
                db.session.rollback()
                print("🔄 Test data rolled back")
                
            except Exception as model_error:
                print(f"❌ Model test failed: {str(model_error)}")
                db.session.rollback()
            
            print("\n🎉 Contact table verification completed!")
            return True
            
    except Exception as e:
        print(f"❌ Error during verification: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = verify_and_create_contact_tables()
    if success:
        print("✅ Verification successful!")
    else:
        print("❌ Verification failed!")
