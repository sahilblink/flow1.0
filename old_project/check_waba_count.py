
#!/usr/bin/env python3
"""
Diagnostic script to check how many WABAs are actually in the database
"""

import os
import sys
from dotenv import load_dotenv

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Import app to get database access
from app import app, db
from models import WhatsAppBusinessAccount, PhoneNumber, UserDetails

def check_waba_data():
    with app.app_context():
        print("🔍 WABA Database Diagnostic")
        print("=" * 50)
        
        # Count total WABAs
        total_wabas = db.session.query(WhatsAppBusinessAccount).count()
        print(f"📊 Total WABAs in database: {total_wabas}")
        
        # List all WABAs with details
        all_wabas = db.session.query(WhatsAppBusinessAccount).all()
        print(f"\n📋 All WABAs in database:")
        for i, waba in enumerate(all_wabas, 1):
            # Get phone count for this WABA
            phone_count = db.session.query(PhoneNumber).filter_by(waba_id=waba.waba_id).count()
            print(f"  {i}. {waba.name}")
            print(f"     WABA ID: {waba.waba_id}")
            print(f"     User ID: {waba.user_id}")
            print(f"     Business Manager: {waba.business_manager_id}")
            print(f"     Phone Numbers: {phone_count}")
            print()
        
        # Check users
        total_users = db.session.query(UserDetails).count()
        print(f"👥 Total users in database: {total_users}")
        
        # List all users
        all_users = db.session.query(UserDetails).all()
        print(f"\n📋 All users in database:")
        for i, user in enumerate(all_users, 1):
            waba_count = db.session.query(WhatsAppBusinessAccount).filter_by(user_id=user.id).count()
            print(f"  {i}. {user.email}")
            print(f"     User ID: {user.id}")
            print(f"     Status: {user.status}")
            print(f"     WABAs: {waba_count}")
            print()
        
        # Show WABA-User relationships
        print(f"🔗 WABA-User Relationships:")
        for waba in all_wabas:
            user = db.session.query(UserDetails).filter_by(id=waba.user_id).first()
            user_email = user.email if user else "Unknown User"
            print(f"  WABA: {waba.name} → User: {user_email} (ID: {waba.user_id})")

if __name__ == "__main__":
    check_waba_data()
