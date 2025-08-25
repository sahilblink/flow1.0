
import requests
import json

def check_webhook_endpoints():
    """Check all webhook endpoints to see which are responding"""
    
    # Your Replit app URL - replace with your actual URL
    base_url = "https://whats-app-automation-v-2-ashishk22.replit.app"
    
    endpoints = [
        "/shopify/webhook/test",
        "/shopify/webhook/checkout/create", 
        "/shopify/webhook/checkout/update",
        "/shopify/webhook/order/paid",
        "/shopify/webhook"  # List endpoint
    ]
    
    print("🔍 Checking Webhook Endpoints")
    print("=" * 50)
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        try:
            # Test with GET first
            response = requests.get(url, timeout=10)
            print(f"✅ {endpoint} - Status: {response.status_code}")
            
            if endpoint == "/shopify/webhook":
                # This should return JSON with available endpoints
                try:
                    data = response.json()
                    print(f"   Available endpoints: {data.get('available_endpoints', [])}")
                except:
                    print(f"   Response: {response.text[:100]}...")
                    
        except requests.exceptions.ConnectionError:
            print(f"❌ {endpoint} - Connection failed")
        except requests.exceptions.Timeout:
            print(f"⏰ {endpoint} - Timeout")
        except Exception as e:
            print(f"❌ {endpoint} - Error: {str(e)}")
    
    print("\n🌐 Make sure to replace 'your-replit-name' with your actual Replit URL!")

if __name__ == '__main__':
    check_webhook_endpoints()
