
#!/usr/bin/env python3
"""
Database inspection script to view all tables and their data
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import AbandonedCart, CartReminder

def inspect_database():
    """Inspect database tables and show sample data"""
    try:
        with app.app_context():
            print("🔍 DATABASE INSPECTION")
            print("=" * 60)
            
            # Get all table names
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            print(f"📋 Total tables in database: {len(existing_tables)}")
            print(f"📋 Tables: {sorted(existing_tables)}")
            print()
            
            # Focus on cart-related tables
            cart_tables = ['abandoned_carts', 'cart_reminders']
            
            for table_name in cart_tables:
                if table_name in existing_tables:
                    print(f"✅ {table_name.upper()} TABLE")
                    print("-" * 40)
                    
                    # Get columns
                    columns = inspector.get_columns(table_name)
                    print(f"📊 Columns ({len(columns)}):")
                    for col in columns:
                        print(f"   • {col['name']:<20} | {col['type']}")
                    
                    # Get row count
                    try:
                        if table_name == 'abandoned_carts':
                            count = db.session.query(AbandonedCart).count()
                            print(f"📈 Records: {count}")
                            
                            # Show sample data if any exists
                            if count > 0:
                                sample = db.session.query(AbandonedCart).limit(3).all()
                                print("📋 Sample records:")
                                for i, record in enumerate(sample, 1):
                                    print(f"   {i}. ID: {record.id}, Phone: {record.phone_number}, Value: ${record.cart_value}")
                        
                        elif table_name == 'cart_reminders':
                            count = db.session.query(CartReminder).count()
                            print(f"📈 Records: {count}")
                            
                            # Show sample data if any exists
                            if count > 0:
                                sample = db.session.query(CartReminder).limit(3).all()
                                print("📋 Sample records:")
                                for i, record in enumerate(sample, 1):
                                    print(f"   {i}. ID: {record.id}, Template: {record.template_name}, Interval: {record.interval_minutes}min")
                    
                    except Exception as query_error:
                        print(f"❌ Error querying {table_name}: {str(query_error)}")
                    
                    print()
                else:
                    print(f"❌ {table_name} table not found")
            
            # Test creating and viewing a sample record
            print("🧪 TESTING RECORD CREATION")
            print("-" * 40)
            
            try:
                # Create a test abandoned cart
                test_cart = AbandonedCart(
                    phone_number="+1234567890",
                    cart_url="https://example.com/cart/restore/test123",
                    cart_value=99.99,
                    items='[{"name": "Test Product", "price": 99.99, "quantity": 1}]'
                )
                
                db.session.add(test_cart)
                db.session.commit()
                
                print(f"✅ Test AbandonedCart created with ID: {test_cart.id}")
                
                # Query it back
                retrieved = db.session.query(AbandonedCart).filter_by(id=test_cart.id).first()
                if retrieved:
                    print(f"✅ Successfully retrieved: {retrieved.phone_number} - ${retrieved.cart_value}")
                
                # Clean up test record
                db.session.delete(test_cart)
                db.session.commit()
                print("🔄 Test record cleaned up")
                
            except Exception as test_error:
                print(f"❌ Test creation failed: {str(test_error)}")
                try:
                    db.session.rollback()
                except:
                    pass
            
            print("\n🎉 Database inspection completed!")
            return True
            
    except Exception as e:
        print(f"❌ Error during database inspection: {str(e)}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = inspect_database()
    sys.exit(0 if success else 1)
