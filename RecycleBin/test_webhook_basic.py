
import requests
import json
from datetime import datetime

def test_basic_webhook():
    """Test the basic webhook test endpoint"""
    
    # Your Replit app URL - replace with your actual URL
    base_url = "https://whats-app-automation-v-2-ashishk22.replit.app"
    
    # Test the simple test endpoint first
    test_url = f"{base_url}/shopify/webhook/test"
    
    print("🚀 Testing Basic Webhook Endpoint")
    print("=" * 50)
    print(f"URL: {test_url}")
    print(f"Timestamp: {datetime.utcnow().isoformat()}")
    print()
    
    try:
        # Test GET request
        print("Testing GET request...")
        response = requests.get(test_url, timeout=30)
        print(f"GET Response Status: {response.status_code}")
        print(f"GET Response Body: {response.text}")
        print()
        
        # Test POST request
        print("Testing POST request...")
        test_payload = {
            "test": "webhook",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        response = requests.post(
            test_url, 
            json=test_payload,
            headers={
                'Content-Type': 'application/json',
                'User-Agent': 'WebhookTest/1.0'
            },
            timeout=30
        )
        
        print(f"POST Response Status: {response.status_code}")
        print(f"POST Response Body: {response.text}")
        
        if response.status_code == 200:
            print("✅ Basic webhook is working!")
            return True
        else:
            print("❌ Basic webhook failed!")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed - app might not be running or URL is wrong")
        return False
    except requests.exceptions.Timeout:
        print("❌ Request timed out")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == '__main__':
    test_basic_webhook()
