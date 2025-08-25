
#!/usr/bin/env python3
"""
Create sample flowcharts for testing phone-specific routing
- Restaurant flowchart for +91 82384 57781
- Interior design flowchart for +91 76784 89535
"""

from app import app, db
from models import FlowchartTemplate
import json
import uuid
from datetime import datetime

def create_sample_flowcharts():
    """Create sample flowcharts for phone-specific testing"""
    
    with app.app_context():
        try:
            print("🍽️ === CREATING SAMPLE FLOWCHARTS ===")
            print("=" * 45)
            
            # Restaurant flowchart for +91 82384 57781
            restaurant_flowchart = {
                "nodes": [
                    {
                        "id": "restaurant-welcome",
                        "type": "Default",
                        "position": {"x": 400, "y": 100},
                        "data": {
                            "name": "Restaurant Welcome",
                            "prompt": "Welcome to our restaurant! I'm here to help you with reservations, menu information, or any questions about our dining experience. How can I assist you today?",
                            "nodeType": "greeting"
                        }
                    },
                    {
                        "id": "restaurant-menu",
                        "type": "Default", 
                        "position": {"x": 400, "y": 250},
                        "data": {
                            "name": "Menu Inquiry",
                            "prompt": "Our menu features authentic cuisine with fresh ingredients. Would you like information about our appetizers, main courses, desserts, or do you have any dietary restrictions I should know about?",
                            "nodeType": "question"
                        }
                    }
                ],
                "edges": [
                    {
                        "id": "restaurant-edge-1",
                        "source": "restaurant-welcome",
                        "target": "restaurant-menu",
                        "type": "custom"
                    }
                ]
            }
            
            # Interior design flowchart for +91 76784 89535
            interior_flowchart = {
                "nodes": [
                    {
                        "id": "interior-welcome",
                        "type": "Default",
                        "position": {"x": 400, "y": 100},
                        "data": {
                            "name": "Interior Design Welcome",
                            "prompt": "Hello! Welcome to our interior design consultation. I'm here to help you create beautiful spaces that reflect your style. Are you looking for residential design, office spaces, or commercial projects?",
                            "nodeType": "greeting"
                        }
                    },
                    {
                        "id": "interior-consultation",
                        "type": "Default",
                        "position": {"x": 400, "y": 250},
                        "data": {
                            "name": "Design Consultation",
                            "prompt": "Great! Let's discuss your vision. What type of design style appeals to you - modern, traditional, minimalist, or something else? Also, what's your approximate budget range for this project?",
                            "nodeType": "question"
                        }
                    }
                ],
                "edges": [
                    {
                        "id": "interior-edge-1",
                        "source": "interior-welcome",
                        "target": "interior-consultation",
                        "type": "custom"
                    }
                ]
            }
            
            # Get WABAs for the phone numbers
            from models import PhoneNumber, WhatsAppBusinessAccount
            
            # Restaurant phone WABA
            restaurant_phone = db.session.query(PhoneNumber).filter(
                PhoneNumber.display_phone_number.like('%82384%57781%')
            ).first()
            
            restaurant_waba_id = restaurant_phone.waba_id if restaurant_phone else "733982826276092"
            
            # Interior phone WABA
            interior_phone = db.session.query(PhoneNumber).filter(
                PhoneNumber.display_phone_number.like('%76784%89535%')
            ).first()
            
            interior_waba_id = interior_phone.waba_id if interior_phone else "1376242890132949"
            
            print(f"📞 Restaurant phone WABA: {restaurant_waba_id}")
            print(f"🏠 Interior phone WABA: {interior_waba_id}")
            
            # Create restaurant flowchart
            restaurant_template = FlowchartTemplate(
                id=str(uuid.uuid4()),
                user_email="system@blink.ai",
                user_id="4d379c1c-8b78-4bdf-89e2-3f2d306adbab",  # Your user ID
                name="Restaurant Booking Flow",
                description="Handles restaurant reservations and menu inquiries for +91 82384 57781",
                flowchart_json=json.dumps(restaurant_flowchart),
                waba_id=restaurant_waba_id,
                display_phone_number="+91 82384 57781",
                is_saved=True
            )
            
            # Create interior flowchart
            interior_template = FlowchartTemplate(
                id=str(uuid.uuid4()),
                user_email="system@blink.ai",
                user_id="4d379c1c-8b78-4bdf-89e2-3f2d306adbab",  # Your user ID
                name="Interior Design Consultation Flow", 
                description="Handles interior design consultations for +91 76784 89535",
                flowchart_json=json.dumps(interior_flowchart),
                waba_id=interior_waba_id,
                display_phone_number="+91 76784 89535",
                is_saved=True
            )
            
            # Save to database
            db.session.add(restaurant_template)
            db.session.add(interior_template)
            db.session.commit()
            
            print(f"✅ Created restaurant flowchart: {restaurant_template.id}")
            print(f"✅ Created interior flowchart: {interior_template.id}")
            print("\n📱 Phone number routing configured:")
            print(f"   +91 82384 57781 → Restaurant Flow")
            print(f"   +91 76784 89535 → Interior Flow")
            
            return True
            
        except Exception as e:
            print(f"❌ Error creating sample flowcharts: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    success = create_sample_flowcharts()
    if success:
        print("\n🎉 Sample flowcharts created successfully!")
        print("💡 Test by sending messages to different phone numbers")
    else:
        print("\n❌ Failed to create sample flowcharts")
