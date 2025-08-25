
#!/usr/bin/env python3
"""
Script to create AbandonedCart and CartReminder tables using Flask app context
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import AbandonedCart, CartReminder

def create_cart_tables():
    """Create AbandonedCart and CartReminder tables"""
    try:
        with app.app_context():
            print("🔄 Creating AbandonedCart and CartReminder tables...")
            
            # Create all tables (this will create only missing tables)
            db.create_all()
            
            # Verify that the tables were created
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            # Check if our target tables exist
            cart_tables = ['abandoned_carts', 'cart_reminders']
            existing_cart_tables = [table for table in cart_tables if table in existing_tables]
            
            print(f"✅ Database operation completed successfully!")
            print(f"📋 Total tables in database: {len(existing_tables)}")
            print(f"🛒 Cart-related tables found: {existing_cart_tables}")
            
            if 'abandoned_carts' in existing_tables:
                print("✅ abandoned_carts table exists")
                
                # Check columns in abandoned_carts table
                abandoned_cart_columns = inspector.get_columns('abandoned_carts')
                print(f"   Columns: {[col['name'] for col in abandoned_cart_columns]}")
            else:
                print("❌ abandoned_carts table not found")
            
            if 'cart_reminders' in existing_tables:
                print("✅ cart_reminders table exists")
                
                # Check columns in cart_reminders table  
                cart_reminder_columns = inspector.get_columns('cart_reminders')
                print(f"   Columns: {[col['name'] for col in cart_reminder_columns]}")
            else:
                print("❌ cart_reminders table not found")
            
            # Test creating sample records to verify the models work
            print("\n🧪 Testing model functionality...")
            
            # Test AbandonedCart model
            test_cart = AbandonedCart(
                phone_number="+1234567890",
                cart_url="https://example.com/cart/restore/test123",
                cart_value=99.99,
                items='[{"name": "Test Product", "price": 99.99, "quantity": 1}]'
            )
            
            db.session.add(test_cart)
            db.session.flush()  # Get the ID without committing
            
            print(f"✅ AbandonedCart test record created with ID: {test_cart.id}")
            
            # Test CartReminder model
            test_reminder = CartReminder(
                template_name="test_template",
                promo_code="TEST20",
                interval_minutes=60,
                active=True
            )
            
            db.session.add(test_reminder)
            db.session.flush()  # Get the ID without committing
            
            print(f"✅ CartReminder test record created with ID: {test_reminder.id}")
            
            # Rollback the test records (we don't want to keep test data)
            db.session.rollback()
            print("🔄 Test records rolled back (not saved to database)")
            
            print("\n🎉 Cart table creation and testing completed successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Error creating cart tables: {str(e)}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        
        # Try to rollback any pending transaction
        try:
            db.session.rollback()
        except:
            pass
            
        return False

if __name__ == "__main__":
    success = create_cart_tables()
    sys.exit(0 if success else 1)
