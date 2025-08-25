
#!/usr/bin/env python3
"""
Script to populate waba_id in existing flowchart_templates and user_sessions records
"""

from app import app, db
from models import FlowchartTemplate, UserSession, WhatsAppBusinessAccount, BusinessManagerAccount

def populate_waba_ids():
    """Populate waba_id in existing records that don't have it"""
    with app.app_context():
        try:
            # Get the first available WABA for user_id = 1
            waba = db.session.query(WhatsAppBusinessAccount).join(
                BusinessManagerAccount
            ).filter_by(user_id=1).first()
            
            if not waba:
                print("❌ No WABA found for user_id=1. Please sync Business Manager data first.")
                return False
            
            waba_id = waba.id
            print(f"✅ Using WABA ID: {waba_id} ({waba.name})")
            
            # Update flowchart_templates without waba_id
            flowcharts_updated = db.session.query(FlowchartTemplate).filter(
                FlowchartTemplate.waba_id.is_(None)
            ).update({FlowchartTemplate.waba_id: waba_id})
            
            # Update user_sessions without waba_id
            sessions_updated = db.session.query(UserSession).filter(
                UserSession.waba_id.is_(None)
            ).update({UserSession.waba_id: waba_id})
            
            db.session.commit()
            
            print(f"✅ Updated {flowcharts_updated} flowchart records with WABA ID")
            print(f"✅ Updated {sessions_updated} session records with WABA ID")
            
            # Verify the updates
            total_flowcharts = db.session.query(FlowchartTemplate).count()
            flowcharts_with_waba = db.session.query(FlowchartTemplate).filter(
                FlowchartTemplate.waba_id.isnot(None)
            ).count()
            
            total_sessions = db.session.query(UserSession).count()
            sessions_with_waba = db.session.query(UserSession).filter(
                UserSession.waba_id.isnot(None)
            ).count()
            
            print(f"\n📊 Final Status:")
            print(f"   Flowcharts: {flowcharts_with_waba}/{total_flowcharts} have WABA ID")
            print(f"   Sessions: {sessions_with_waba}/{total_sessions} have WABA ID")
            
            return True
            
        except Exception as e:
            print(f"❌ Error populating WABA IDs: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    success = populate_waba_ids()
    if success:
        print("\n🎉 WABA ID population completed successfully!")
    else:
        print("\n❌ WABA ID population failed!")
