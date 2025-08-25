
#!/usr/bin/env python3
"""
Create ContactList and Contact tables with proper UUID primary keys and foreign keys
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import ContactList, Contact, UserDetails
from sqlalchemy import text

def create_contact_tables():
    """Create contact tables with proper UUID primary keys and foreign key handling"""
    try:
        with app.app_context():
            print("🔍 CREATING CONTACT TABLES WITH UUID SUPPORT")
            print("=" * 55)
            
            # Get current table count
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            print(f"📋 Current tables ({len(existing_tables)}): {sorted(existing_tables)}")
            
            # Check user_details table structure
            if 'user_details' in existing_tables:
                columns = inspector.get_columns('user_details')
                user_id_type = None
                for col in columns:
                    if col['name'] == 'id':
                        user_id_type = str(col['type'])
                        print(f"🔍 user_details.id type: {user_id_type}")
                        break
            
            # Check if contact tables already exist
            contact_tables_exist = {
                'contact_lists': 'contact_lists' in existing_tables,
                'contacts': 'contacts' in existing_tables
            }
            
            print("\n🔍 Contact table status:")
            for table_name, exists in contact_tables_exist.items():
                status = "✅ EXISTS" if exists else "❌ MISSING"
                print(f"   {table_name}: {status}")
            
            # Drop existing contact tables if they exist (to recreate with correct UUID structure)
            if contact_tables_exist['contacts']:
                print("\n🗑️ Dropping existing contacts table...")
                db.session.execute(text("DROP TABLE IF EXISTS contacts CASCADE;"))
                
            if contact_tables_exist['contact_lists']:
                print("🗑️ Dropping existing contact_lists table...")
                db.session.execute(text("DROP TABLE IF EXISTS contact_lists CASCADE;"))
            
            db.session.commit()
            
            # Create contact tables using SQLAlchemy models (ensures UUID support)
            print("\n🔧 Creating contact_lists table with UUID support...")
            ContactList.__table__.create(db.engine, checkfirst=True)
            
            print("🔧 Creating contacts table with UUID support...")
            Contact.__table__.create(db.engine, checkfirst=True)
            
            db.session.commit()
            print("✅ Tables created successfully with UUID support")
            
            # Verify creation
            updated_tables = inspector.get_table_names()
            print(f"📋 Updated table count: {len(updated_tables)}")
            
            # Check contact tables again and show structure
            for table_name in ['contact_lists', 'contacts']:
                if table_name in updated_tables:
                    print(f"✅ {table_name} table created successfully")
                    
                    # Show table structure
                    columns = inspector.get_columns(table_name)
                    print(f"   📊 Columns:")
                    for col in columns:
                        print(f"      - {col['name']}: {col['type']} {'(PK)' if col.get('primary_key') else ''}")
                else:
                    print(f"❌ {table_name} table still missing")
            
            # Test model functionality with UUID
            print("\n🧪 Testing ContactList and Contact models with UUID...")
            
            try:
                # First, ensure we have a test user
                test_user = UserDetails.query.first()
                if not test_user:
                    print("Creating test user...")
                    test_user = UserDetails.create_user("test@example.com", "password123")
                    db.session.add(test_user)
                    db.session.commit()
                
                test_user_id = test_user.id
                print(f"Using test user ID: {test_user_id} (type: {type(test_user_id)})")
                
                # Test creating a contact list with UUID
                test_list = ContactList(
                    name="Test Contact List",
                    user_id=test_user_id
                )
                db.session.add(test_list)
                db.session.flush()  # Get ID without committing
                
                print(f"✅ ContactList model test passed (ID: {test_list.id}, type: {type(test_list.id)})")
                
                # Test creating a contact with UUID
                test_contact = Contact(
                    name="Test Contact",
                    phone_number="+1234567890",
                    list_id=test_list.id,
                    user_id=test_user_id
                )
                db.session.add(test_contact)
                db.session.flush()  # Get ID without committing
                
                print(f"✅ Contact model test passed (ID: {test_contact.id}, type: {type(test_contact.id)})")
                
                # Test relationship
                print(f"✅ Contact belongs to list: {test_contact.contact_list.name}")
                print(f"✅ Contact belongs to user: {test_contact.user.email}")
                
                # Rollback test data
                db.session.rollback()
                print("🔄 Test data rolled back")
                
            except Exception as model_error:
                print(f"❌ Model test failed: {str(model_error)}")
                import traceback
                traceback.print_exc()
                db.session.rollback()
            
            # Final verification
            final_tables = inspector.get_table_names()
            if 'contact_lists' in final_tables and 'contacts' in final_tables:
                print(f"\n🎉 SUCCESS! Contact tables created with UUID support. Database now has {len(final_tables)} tables")
                return True
            else:
                print(f"\n❌ FAILURE! Contact tables not created properly")
                return False
            
    except Exception as e:
        print(f"❌ Error creating contact tables: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_contact_tables()
    if success:
        print("✅ Contact tables creation successful!")
    else:
        print("❌ Contact tables creation failed!")
