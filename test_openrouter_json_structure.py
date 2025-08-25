
#!/usr/bin/env python3
"""Test script to validate OpenRouter JSON structure matches backend expectations"""

import requests
import json
import time

def test_openrouter_json_structure():
    """Test if OpenRouter generates JSON that matches backend expectations"""
    print("🧪 Testing OpenRouter JSON Structure...")
    print("=" * 60)
    
    base_url = "http://127.0.0.1:5000"
    
    # Test prompt
    test_prompt = "Create a simple restaurant order flowchart with greeting, menu, ordering, and confirmation"
    
    print(f"📝 Test Prompt: {test_prompt}")
    print(f"🌐 Testing against: {base_url}")
    print("-" * 60)
    
    try:
        # Step 1: Test the AI generation directly
        print("Step 1: Testing AI flowchart generation...")
        
        response = requests.post(
            f"{base_url}/generate-ai-flowchart",
            json={"goal": test_prompt, "use_case": test_prompt},
            timeout=90
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                print("✅ Generation: SUCCESS")
                
                flowchart = result.get('flowchart', {})
                
                # Validate JSON structure
                print("\n📋 Validating JSON Structure...")
                
                # Check top-level structure
                required_keys = ['nodes', 'edges']
                for key in required_keys:
                    if key in flowchart:
                        print(f"✅ Has '{key}' key")
                    else:
                        print(f"❌ Missing '{key}' key")
                        return False
                
                nodes = flowchart.get('nodes', [])
                edges = flowchart.get('edges', [])
                
                print(f"✅ Nodes count: {len(nodes)}")
                print(f"✅ Edges count: {len(edges)}")
                
                # Validate node structure
                if nodes:
                    print("\n🔍 Validating Node Structure...")
                    first_node = nodes[0]
                    
                    required_node_keys = ['id', 'data', 'type', 'position']
                    for key in required_node_keys:
                        if key in first_node:
                            print(f"✅ Node has '{key}' key")
                        else:
                            print(f"❌ Node missing '{key}' key")
                    
                    # Validate node data structure
                    node_data = first_node.get('data', {})
                    required_data_keys = ['name', 'prompt']
                    for key in required_data_keys:
                        if key in node_data:
                            print(f"✅ Node data has '{key}' key")
                        else:
                            print(f"❌ Node data missing '{key}' key")
                    
                    # Check if prompt has structured format
                    prompt = node_data.get('prompt', '')
                    if '#Background' in prompt or '#Goal' in prompt:
                        print("✅ Node prompt has structured format")
                    else:
                        print("⚠️ Node prompt lacks structured format")
                
                # Validate edge structure
                if edges:
                    print("\n🔍 Validating Edge Structure...")
                    first_edge = edges[0]
                    
                    required_edge_keys = ['id', 'data', 'type', 'source', 'target']
                    for key in required_edge_keys:
                        if key in first_edge:
                            print(f"✅ Edge has '{key}' key")
                        else:
                            print(f"❌ Edge missing '{key}' key")
                    
                    # Validate edge data structure
                    edge_data = first_edge.get('data', {})
                    required_edge_data_keys = ['label', 'description', 'condition', 'alwaysPick']
                    for key in required_edge_data_keys:
                        if key in edge_data:
                            print(f"✅ Edge data has '{key}' key")
                        else:
                            print(f"❌ Edge data missing '{key}' key")
                
                # Test if structure can be saved to database
                print("\n💾 Testing Database Compatibility...")
                
                try:
                    # This should match what the backend expects
                    json_string = json.dumps(flowchart)
                    parsed_back = json.loads(json_string)
                    print("✅ JSON serialization/deserialization works")
                    
                    # Check if it matches expected Standard JSON format
                    if (len(nodes) >= 3 and 
                        all('id' in node for node in nodes) and
                        all('data' in node for node in nodes) and
                        all('source' in edge and 'target' in edge for edge in edges)):
                        print("✅ Structure matches Standard JSON format")
                        return True
                    else:
                        print("❌ Structure doesn't match Standard JSON format")
                        return False
                        
                except Exception as e:
                    print(f"❌ JSON serialization failed: {str(e)}")
                    return False
                
            else:
                error = result.get('error', 'Unknown error')
                print(f"❌ Generation failed: {error}")
                return False
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_openrouter_json_structure()
    if success:
        print("\n✅ OpenRouter JSON structure is compatible with backend!")
    else:
        print("\n❌ OpenRouter JSON structure has compatibility issues.")
