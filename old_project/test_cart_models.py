
#!/usr/bin/env python3
"""
Test script to verify AbandonedCart and CartReminder models are working correctly
"""

import os
import sys
from datetime import datetime
import json

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app
from models import db, AbandonedCart, CartReminder, UserDetails

def test_cart_models():
    """Test the AbandonedCart and CartReminder models"""
    
    with app.app_context():
        try:
            print("🔄 Testing AbandonedCart and CartReminder models...")
            
            # Test creating an AbandonedCart record
            sample_items = json.dumps([
                {"name": "iPhone 15", "price": 999.99, "quantity": 1},
                {"name": "AirPods Pro", "price": 249.99, "quantity": 1}
            ])
            
            abandoned_cart = AbandonedCart(
                phone_number="+1234567890",
                cart_url="https://shop.example.com/cart/restore/abc123",
                cart_value=1249.98,
                items=sample_items,
                reminder_sent=False,
                recovered=False
            )
            
            db.session.add(abandoned_cart)
            db.session.commit()
            print("✅ AbandonedCart record created successfully")
            
            # Test creating a CartReminder record
            cart_reminder = CartReminder(
                template_name="cart_abandonment_template",
                promo_code="SAVE20",
                interval_minutes=60,
                active=True
            )
            
            db.session.add(cart_reminder)
            db.session.commit()
            print("✅ CartReminder record created successfully")
            
            # Test querying the records
            all_carts = AbandonedCart.query.all()
            all_reminders = CartReminder.query.all()
            
            print(f"📊 Found {len(all_carts)} abandoned cart(s)")
            print(f"📊 Found {len(all_reminders)} cart reminder(s)")
            
            if all_carts:
                cart = all_carts[0]
                print(f"   Cart: {cart.phone_number} - ${cart.cart_value}")
                
            if all_reminders:
                reminder = all_reminders[0]
                print(f"   Reminder: {reminder.template_name} - {reminder.interval_minutes}min")
            
            print("🎉 All cart models are working correctly!")
            return True
            
        except Exception as e:
            print(f"❌ Error testing cart models: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    success = test_cart_models()
    sys.exit(0 if success else 1)
