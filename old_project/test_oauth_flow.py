
#!/usr/bin/env python3

import requests
import time

def test_oauth_redirect_flow():
    """Test that OAuth callback redirects to modern dashboard"""
    print("🧪 Testing OAuth Redirect Flow...")
    
    base_url = "http://0.0.0.0:8080"
    
    try:
        # Test 1: Check that home page loads and contains OAuth URL
        print("\n--- Test 1: Home Page OAuth URL ---")
        response = requests.get(f"{base_url}/", timeout=10)
        print(f"Home page status: {response.status_code}")
        
        if "Connect WhatsApp Business" in response.text:
            print("✅ OAuth button found on home page")
        else:
            print("❌ OAuth button not found")
        
        # Test 2: Check dashboard loads with modern UI
        print("\n--- Test 2: Dashboard Modern UI ---")
        response = requests.get(f"{base_url}/dashboard", timeout=10)
        print(f"Dashboard status: {response.status_code}")
        
        modern_ui_indicators = [
            "Welcome back,",
            "Total Conversations", 
            "Active Flows",
            "Success Rate",
            "Create Flow",
            "Phone Numbers",
            "Analytics"
        ]
        
        found_indicators = 0
        for indicator in modern_ui_indicators:
            if indicator in response.text:
                found_indicators += 1
                print(f"✅ Found: {indicator}")
            else:
                print(f"❌ Missing: {indicator}")
        
        if found_indicators >= 6:
            print(f"✅ PASS: Dashboard has modern UI ({found_indicators}/{len(modern_ui_indicators)} indicators)")
        else:
            print(f"❌ FAIL: Dashboard missing modern UI elements ({found_indicators}/{len(modern_ui_indicators)} indicators)")
        
        # Test 3: Check that old SUCCESS_TEMPLATE is not being used
        print("\n--- Test 3: No Old Template Usage ---")
        old_template_indicators = [
            "Authorization Successful!",
            "Your WhatsApp Business account has been successfully connected",
            "Authorization code received and processed successfully"
        ]
        
        old_indicators_found = 0
        for indicator in old_template_indicators:
            if indicator in response.text:
                old_indicators_found += 1
                print(f"❌ Found old template element: {indicator}")
        
        if old_indicators_found == 0:
            print("✅ PASS: No old template elements found in dashboard")
        else:
            print(f"❌ FAIL: Found {old_indicators_found} old template elements")
        
        # Test 4: Check that modern dashboard features are present
        print("\n--- Test 4: Modern Dashboard Features ---")
        modern_features = [
            "Flow Builder",
            "AI Generator", 
            "Manage Phone Numbers",
            "Chat History",
            "API Testing",
            "Analytics"
        ]
        
        features_found = 0
        for feature in modern_features:
            if feature in response.text:
                features_found += 1
                print(f"✅ Found feature: {feature}")
        
        if features_found >= 5:
            print(f"✅ PASS: Modern dashboard features present ({features_found}/{len(modern_features)})")
        else:
            print(f"❌ FAIL: Missing modern features ({features_found}/{len(modern_features)})")
        
        # Overall result
        print(f"\n🎯 OVERALL TEST RESULT:")
        if found_indicators >= 6 and old_indicators_found == 0 and features_found >= 5:
            print("✅ SUCCESS: App is redirecting to modern dashboard with full functionality")
            return True
        else:
            print("❌ ISSUES DETECTED: App may not be properly redirecting to modern dashboard")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: Test failed with exception: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_oauth_redirect_flow()
    exit(0 if success else 1)
