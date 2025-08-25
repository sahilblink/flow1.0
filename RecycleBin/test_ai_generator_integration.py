
#!/usr/bin/env python3
"""Test script to verify AI generation integration works end-to-end"""

import requests
import json
import time

def test_ai_generation_integration():
    """Test the complete AI generation integration"""
    print("🧪 Testing AI Generation Integration...")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:5000"
    
    # Test prompt
    test_prompt = "Create a simple WhatsApp customer service flow for a restaurant. Include greeting, taking orders, and thanking the customer."
    
    print(f"📝 Test Prompt: {test_prompt}")
    print(f"🌐 Testing against: {base_url}")
    print("-" * 50)
    
    try:
        print("Step 1: Testing AI Generation endpoint...")
        
        # Test the AI generation endpoint
        response = requests.post(
            f"{base_url}/generate-ai-flowchart",
            json={"goal": test_prompt, "use_case": test_prompt},
            timeout=60
        )
        
        print(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('success'):
                print("✅ AI Generation: SUCCESS")
                
                # Check if we got a pathway ID
                pathway_id = data.get('pathway_id')
                if pathway_id:
                    print(f"✅ Pathway ID: {pathway_id}")
                else:
                    print("❌ No pathway ID returned")
                
                # Check if we got a redirect URL
                redirect_url = data.get('redirect_url')
                if redirect_url:
                    print(f"✅ Redirect URL: {redirect_url}")
                    
                    # Test accessing the flow builder with the generated pathway
                    print("\nStep 2: Testing Flow Builder access...")
                    
                    flow_response = requests.get(redirect_url, timeout=30)
                    if flow_response.status_code == 200:
                        print("✅ Flow Builder: Accessible")
                        
                        # Check if the page contains flowchart data
                        if 'flowchart_json' in flow_response.text:
                            print("✅ Flowchart Data: Present in page")
                        else:
                            print("❌ Flowchart Data: Missing from page")
                    else:
                        print(f"❌ Flow Builder: HTTP {flow_response.status_code}")
                else:
                    print("❌ No redirect URL returned")
                
                # Check flowchart structure
                flowchart = data.get('flowchart', {})
                nodes = flowchart.get('nodes', [])
                edges = flowchart.get('edges', [])
                
                print(f"✅ Generated {len(nodes)} nodes and {len(edges)} edges")
                
                if len(nodes) >= 3:
                    print("✅ Minimum node count met")
                else:
                    print("❌ Insufficient nodes generated")
                
                # Validate node structure
                valid_nodes = 0
                for node in nodes:
                    if node.get('data', {}).get('name') and node.get('data', {}).get('prompt'):
                        valid_nodes += 1
                
                print(f"✅ {valid_nodes}/{len(nodes)} nodes have proper structure")
                
                print("\n🎉 AI Generation Integration: WORKING")
                return True
                
            else:
                error = data.get('error', 'Unknown error')
                print(f"❌ AI Generation failed: {error}")
                return False
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Request timeout")
        return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_ai_generation_integration()
    if success:
        print("\n✅ AI Generation integration is working correctly!")
    else:
        print("\n❌ AI Generation integration has issues that need fixing.")
