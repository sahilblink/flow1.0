
#!/usr/bin/env python3
"""
Script to populate display_phone_number field for existing flowchart_templates records
"""

import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def populate_display_phone_numbers():
    """Populate display_phone_number for existing flowchart records"""
    from app import app, db
    from models import FlowchartTemplate, WhatsAppBusinessAccount, BusinessManagerAccount, PhoneNumber
    
    with app.app_context():
        try:
            print("🔄 Starting display_phone_number population...")
            
            # Get the first available WABA and phone number for user_id = 1
            waba = db.session.query(WhatsAppBusinessAccount).join(
                BusinessManagerAccount
            ).filter_by(user_id=1).first()
            
            if not waba:
                print("❌ No WABA found for user_id=1. Please sync Business Manager data first.")
                return False
            
            waba_id = waba.id
            print(f"✅ Using WABA ID: {waba_id} ({waba.name})")
            
            # Get display phone number for this WABA
            phone = db.session.query(PhoneNumber).filter_by(waba_id=waba_id).first()
            display_phone_number = None
            
            if phone:
                display_phone_number = phone.display_phone_number
                print(f"✅ Using display phone number: {display_phone_number}")
            else:
                print("⚠️ No phone number found in database, using fallback")
                display_phone_number = "+91 82384 57781"  # Fallback from your logs
            
            # Update flowchart_templates without display_phone_number
            flowcharts_to_update = db.session.query(FlowchartTemplate).filter(
                db.or_(
                    FlowchartTemplate.display_phone_number.is_(None),
                    FlowchartTemplate.display_phone_number == ""
                )
            ).all()
            
            print(f"📊 Found {len(flowcharts_to_update)} flowcharts to update")
            
            updated_count = 0
            for flowchart in flowcharts_to_update:
                flowchart.display_phone_number = display_phone_number
                flowchart.waba_id = waba_id  # Also ensure waba_id is set
                flowchart.updated_at = datetime.utcnow()
                updated_count += 1
                print(f"   ✅ Updated flowchart {flowchart.id[:8]}... with phone {display_phone_number}")
            
            db.session.commit()
            
            print(f"✅ Updated {updated_count} flowchart records with display phone number")
            
            # Verify the updates
            total_flowcharts = db.session.query(FlowchartTemplate).count()
            flowcharts_with_phone = db.session.query(FlowchartTemplate).filter(
                FlowchartTemplate.display_phone_number.isnot(None),
                FlowchartTemplate.display_phone_number != ""
            ).count()
            
            print(f"📊 Final status:")
            print(f"   Total flowcharts: {total_flowcharts}")
            print(f"   With display_phone_number: {flowcharts_with_phone}")
            print(f"   Missing display_phone_number: {total_flowcharts - flowcharts_with_phone}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error during population: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    print("📱 === POPULATE DISPLAY PHONE NUMBERS ===")
    success = populate_display_phone_numbers()
    print("=" * 50)
    
    if success:
        print("✅ Population completed successfully!")
        print("💡 All flowchart templates now have display_phone_number populated")
    else:
        print("❌ Population failed. Please check the error messages above.")
