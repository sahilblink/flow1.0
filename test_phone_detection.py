#!/usr/bin/env python3
"""
Test script to verify phone number detection fix
"""

def test_phone_detection():
    """Test the phone number detection logic"""
    
    # Test webhook data structures for both phone numbers
    test_cases = [
        {
            "name": "Message to +91 82384 57781",
            "webhook_data": {
                "metadata": {
                    "display_phone_number": "918238457781",
                    "phone_number_id": "637499052789638"
                }
            },
            "expected_phone": "+91 82384 57781",
            "expected_waba_id": 6
        },
        {
            "name": "Message to +91 76784 89535", 
            "webhook_data": {
                "metadata": {
                    "display_phone_number": "917678489535",
                    "phone_number_id": "676360122235714"
                }
            },
            "expected_phone": "+91 76784 89535",
            "expected_waba_id": 7
        }
    ]
    
    print("🧪 PHONE DETECTION TEST")
    print("=" * 50)
    
    # Import after Flask app context
    from app import app
    with app.app_context():
        from app.whatsapp.services import detect_receiving_phone_number
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n{i}. {test_case['name']}")
            print(f"   Webhook phone_number_id: {test_case['webhook_data']['metadata']['phone_number_id']}")
            
            # Test the detection function
            result = detect_receiving_phone_number(test_case['webhook_data'])
            
            if result:
                waba_internal_id, phone_number_id, display_phone_number = result
                print(f"   ✅ DETECTED: {display_phone_number} (WABA ID: {waba_internal_id})")
                
                # Verify correctness
                if display_phone_number == test_case['expected_phone'] and waba_internal_id == test_case['expected_waba_id']:
                    print(f"   ✅ CORRECT: Phone routing is working!")
                else:
                    print(f"   ❌ INCORRECT: Expected {test_case['expected_phone']} (WABA {test_case['expected_waba_id']})")
            else:
                print(f"   ❌ FAILED: No phone detected")
    
    print("\n" + "=" * 50)
    print("🎯 SUMMARY: Phone detection test completed")

if __name__ == "__main__":
    test_phone_detection()