
#!/usr/bin/env python3
"""
Update existing flowcharts with proper names for phone-specific routing
"""

from app import app, db
from models import FlowchartTemplate

def update_flowchart_names():
    """Update flowchart names for proper phone routing"""
    
    with app.app_context():
        try:
            print("🔄 === UPDATING FLOWCHART NAMES ===")
            print("=" * 40)
            
            # Update restaurant flowchart (WABA: 733982826276092)
            restaurant_flowchart = db.session.query(FlowchartTemplate).filter_by(
                waba_id="733982826276092"
            ).order_by(FlowchartTemplate.updated_at.desc()).first()
            
            if restaurant_flowchart:
                restaurant_flowchart.name = "Restaurant Booking & Menu Flow"
                restaurant_flowchart.description = "Handles restaurant reservations, menu inquiries, and table bookings for +91 82384 57781"
                print(f"✅ Updated restaurant flowchart: {restaurant_flowchart.id}")
                print(f"   Name: {restaurant_flowchart.name}")
                print(f"   Phone: +91 82384 57781")
            else:
                print("❌ No restaurant flowchart found for WABA 733982826276092")
            
            # Update interior flowchart (WABA: 1376242890132949)
            interior_flowchart = db.session.query(FlowchartTemplate).filter_by(
                waba_id="1376242890132949"
            ).order_by(FlowchartTemplate.updated_at.desc()).first()
            
            if interior_flowchart:
                interior_flowchart.name = "Interior Design Consultation Flow"
                interior_flowchart.description = "Handles interior design consultations, quotes, and project inquiries for +91 76784 89535"
                print(f"✅ Updated interior flowchart: {interior_flowchart.id}")
                print(f"   Name: {interior_flowchart.name}")
                print(f"   Phone: +91 76784 89535")
            else:
                print("❌ No interior flowchart found for WABA 1376242890132949")
            
            # Commit changes
            db.session.commit()
            print("\n🎉 Flowchart names updated successfully!")
            print("\n📱 Phone routing configured:")
            print("   +91 82384 57781 → Restaurant Booking & Menu Flow")
            print("   +91 76784 89535 → Interior Design Consultation Flow")
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating flowchart names: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    success = update_flowchart_names()
    if success:
        print("\n✅ Update completed! Your phone numbers will now route to different flowcharts.")
    else:
        print("\n❌ Update failed")
