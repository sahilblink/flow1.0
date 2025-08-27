#!/usr/bin/env python3
"""Test script to verify template API works with proper session"""

import requests
import json

# Test the API endpoint with session simulation
def test_template_api():
    url = "http://localhost:5000/api/broadcast/templates"
    
    # Create a session to simulate browser behavior
    session = requests.Session()
    
    # First, simulate login by accessing the main page to establish session
    login_response = session.get("http://localhost:5000/")
    print(f"Login page status: {login_response.status_code}")
    
    # Now test the API endpoint with the session
    api_response = session.get(url)
    print(f"API status: {api_response.status_code}")
    print(f"API response: {api_response.text[:200]}")
    
    try:
        data = api_response.json()
        if data.get('success'):
            templates = data.get('templates', [])
            print(f"✅ Success! Found {len(templates)} templates:")
            for template in templates:
                print(f"  - {template.get('name')} ({template.get('category')})")
        else:
            print(f"❌ API returned error: {data.get('error')}")
    except json.JSONDecodeError:
        print(f"❌ Invalid JSON response: {api_response.text}")

if __name__ == "__main__":
    test_template_api()