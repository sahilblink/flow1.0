
#!/usr/bin/env python3
"""
Diagnostic script to check WhatsApp LLM integration issues
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

def check_configuration():
    """Check all configuration variables"""
    print("🔍 === WHATSAPP LLM CONFIGURATION CHECK ===")
    print("=" * 50)
    
    # Check environment variables
    config_issues = []
    
    meta_access_token = os.environ.get('META_ACCESS_TOKEN')
    if not meta_access_token or meta_access_token == 'YOUR_FRESH_TOKEN_HERE':
        config_issues.append("❌ META_ACCESS_TOKEN not set or is placeholder")
    else:
        print(f"✅ META_ACCESS_TOKEN: {meta_access_token[:20]}...")
    
    openrouter_key = os.environ.get('OPENROUTER_API_KEY')
    if not openrouter_key or openrouter_key in ['your-openrouter-key-here', 'your_openrouter_key_here']:
        config_issues.append("❌ OPENROUTER_API_KEY not set or is placeholder")
    else:
        print(f"✅ OPENROUTER_API_KEY: {openrouter_key[:20]}...")
    
    phone_number_id = os.environ.get('PHONE_NUMBER_ID')
    if not phone_number_id:
        config_issues.append("❌ PHONE_NUMBER_ID not set")
    else:
        print(f"✅ PHONE_NUMBER_ID: {phone_number_id}")
    
    waba_id = os.environ.get('WABA_ID')
    if not waba_id:
        config_issues.append("❌ WABA_ID not set")
    else:
        print(f"✅ WABA_ID: {waba_id}")
    
    verify_token = os.environ.get('VERIFY_TOKEN')
    if not verify_token:
        config_issues.append("❌ VERIFY_TOKEN not set")
    else:
        print(f"✅ VERIFY_TOKEN: {verify_token}")
    
    return config_issues

def test_openrouter_api():
    """Test OpenRouter API connectivity"""
    print("\n🤖 === TESTING OPENROUTER API ===")
    
    openrouter_key = os.environ.get('OPENROUTER_API_KEY')
    if not openrouter_key or openrouter_key in ['your-openrouter-key-here', 'your_openrouter_key_here']:
        print("❌ OpenRouter API key not configured")
        return False
    
    try:
        headers = {
            "Authorization": f"Bearer {openrouter_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "openai/gpt-3.5-turbo",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say hello in 5 words or less."}
            ],
            "max_tokens": 20
        }
        
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if 'choices' in result and result['choices']:
                reply = result['choices'][0]['message']['content']
                print(f"✅ OpenRouter API working: '{reply}'")
                return True
            else:
                print(f"❌ OpenRouter API response missing choices: {result}")
                return False
        else:
            print(f"❌ OpenRouter API error {response.status_code}: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ OpenRouter API test failed: {str(e)}")
        return False

def test_meta_api():
    """Test Meta WhatsApp API"""
    print("\n📱 === TESTING META WHATSAPP API ===")
    
    meta_access_token = os.environ.get('META_ACCESS_TOKEN')
    phone_number_id = os.environ.get('PHONE_NUMBER_ID')
    
    if not meta_access_token or meta_access_token == 'YOUR_FRESH_TOKEN_HERE':
        print("❌ Meta access token not configured")
        return False
        
    if not phone_number_id:
        print("❌ Phone number ID not configured")
        return False
    
    # Test token validity
    try:
        url = "https://graph.facebook.com/me"
        params = {'access_token': meta_access_token}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            user_data = response.json()
            print(f"✅ Meta token valid - User: {user_data.get('name', 'Unknown')}")
        else:
            print(f"❌ Meta token invalid: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Meta token test failed: {str(e)}")
        return False
    
    # Test phone number access
    try:
        url = f"https://graph.facebook.com/v18.0/{phone_number_id}"
        params = {'access_token': meta_access_token}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            phone_data = response.json()
            print(f"✅ Phone number accessible: {phone_data.get('display_phone_number', 'Unknown')}")
            return True
        else:
            print(f"❌ Phone number not accessible: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Phone number test failed: {str(e)}")
        return False

def check_database():
    """Check database connectivity and flowcharts"""
    print("\n💾 === CHECKING DATABASE ===")
    
    try:
        from app import app, db
        from models import FlowchartTemplate, ChatLog
        
        with app.app_context():
            # Check flowcharts
            flowchart_count = db.session.query(FlowchartTemplate).count()
            print(f"📊 Flowcharts in database: {flowchart_count}")
            
            if flowchart_count > 0:
                latest_flowchart = db.session.query(FlowchartTemplate).order_by(
                    FlowchartTemplate.created_at.desc()).first()
                print(f"✅ Latest flowchart: {latest_flowchart.name}")
                
                # Check if flowchart has valid JSON
                try:
                    flowchart_data = json.loads(latest_flowchart.flowchart_json)
                    nodes = flowchart_data.get('nodes', [])
                    edges = flowchart_data.get('edges', [])
                    print(f"✅ Flowchart structure: {len(nodes)} nodes, {len(edges)} edges")
                except json.JSONDecodeError:
                    print("❌ Flowchart JSON is invalid")
            else:
                print("⚠️ No flowcharts found - will use default responses")
            
            # Check recent chat logs
            recent_chats = db.session.query(ChatLog).order_by(
                ChatLog.timestamp.desc()).limit(5).all()
            print(f"📝 Recent chat logs: {len(recent_chats)}")
            
            for chat in recent_chats[:3]:
                print(f"   - {chat.role}: {chat.message[:50]}...")
                
        return True
        
    except Exception as e:
        print(f"❌ Database check failed: {str(e)}")
        return False

def main():
    """Run all diagnostic checks"""
    print("🚀 Starting WhatsApp LLM diagnostics...\n")
    
    # Check configuration
    config_issues = check_configuration()
    
    # Test APIs
    openrouter_ok = test_openrouter_api()
    meta_ok = test_meta_api()
    db_ok = check_database()
    
    # Summary
    print("\n📋 === DIAGNOSTIC SUMMARY ===")
    print("=" * 30)
    
    if config_issues:
        print("❌ Configuration Issues:")
        for issue in config_issues:
            print(f"   {issue}")
    else:
        print("✅ Configuration: All variables set")
    
    print(f"🤖 OpenRouter API: {'✅ Working' if openrouter_ok else '❌ Failed'}")
    print(f"📱 Meta WhatsApp API: {'✅ Working' if meta_ok else '❌ Failed'}")
    print(f"💾 Database: {'✅ Working' if db_ok else '❌ Failed'}")
    
    if config_issues or not openrouter_ok or not meta_ok:
        print("\n🔧 NEXT STEPS:")
        if config_issues:
            print("1. Fix configuration issues in .env file")
        if not openrouter_ok:
            print("2. Check OpenRouter API key and account")
        if not meta_ok:
            print("3. Check Meta access token and phone number ID")
        print("4. Restart the application after fixes")
    else:
        print("\n✅ All systems operational! WhatsApp LLM should be working.")

if __name__ == "__main__":
    main()
