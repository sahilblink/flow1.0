
#!/usr/bin/env python3
"""Test script for AI flowchart generation"""

import requests
import json
import time

def test_ai_generation():
    """Test the AI flowchart generation endpoint"""
    print("🧪 Testing AI Flowchart Generation...")
    
    # Test data
    test_prompts = [
        "Create a customer support flowchart for a restaurant that takes orders via WhatsApp",
        "Build a WhatsApp automation for a fitness center handling membership inquiries",
        "Design a WhatsApp flow for an e-commerce store handling product questions"
    ]
    
    base_url = "http://0.0.0.0:5000"
    
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n--- Test {i}: {prompt[:50]}... ---")
        
        try:
            # Make request
            response = requests.post(
                f"{base_url}/api/generate-flowchart",
                json={"prompt": prompt},
                timeout=90
            )
            
            print(f"Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('success'):
                    flowchart = data.get('flowchart', {})
                    nodes = flowchart.get('nodes', [])
                    edges = flowchart.get('edges', [])
                    
                    print(f"✅ SUCCESS: Generated {len(nodes)} nodes and {len(edges)} edges")
                    
                    # Verify minimum 6 nodes
                    if len(nodes) >= 6:
                        print(f"✅ PASS: Generated {len(nodes)} nodes (minimum 6 required)")
                    else:
                        print(f"❌ FAIL: Only {len(nodes)} nodes generated (minimum 6 required)")
                    
                    # Check node content quality
                    valid_nodes = 0
                    for node in nodes:
                        if node.get('data', {}).get('name') and node.get('data', {}).get('prompt'):
                            valid_nodes += 1
                    
                    print(f"✅ CONTENT: {valid_nodes}/{len(nodes)} nodes have proper content")
                    
                    # Show node names
                    print("Node Names:")
                    for node in nodes:
                        name = node.get('data', {}).get('name', 'Unnamed')
                        print(f"  - {name}")
                    
                else:
                    print(f"❌ FAIL: {data.get('error', 'Unknown error')}")
                    
            else:
                print(f"❌ FAIL: HTTP {response.status_code}")
                print(f"Response: {response.text}")
                
        except requests.exceptions.Timeout:
            print("❌ TIMEOUT: Request took too long")
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
    
    print("\n🏁 AI Generation Test Complete!")

if __name__ == "__main__":
    test_ai_generation()
