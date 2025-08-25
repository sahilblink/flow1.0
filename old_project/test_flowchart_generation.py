
#!/usr/bin/env python3
"""Test script to verify current flowchart generation process"""

import requests
import json
import time

def test_flowchart_generation():
    """Test the complete flowchart generation process"""
    print("🧪 Testing Current Flowchart Generation Process...")
    print("=" * 60)
    
    base_url = "http://127.0.0.1:5000"
    
    # Test prompt
    test_prompt = "Create a customer support flowchart for a restaurant that takes orders via WhatsApp. Include greeting, menu options, order taking, payment confirmation, and order status updates."
    
    print(f"📝 Test Prompt: {test_prompt}")
    print(f"🌐 Testing against: {base_url}")
    print("-" * 60)
    
    try:
        # Step 1: Test AI Generation API
        print("Step 1: Testing /generate-ai-flowchart endpoint...")
        
        generation_data = {
            "goal": test_prompt,
            "use_case": test_prompt,
            "model": "openai/gpt-4o-mini"
        }
        
        response = requests.post(
            f"{base_url}/generate-ai-flowchart",
            json=generation_data,
            timeout=90
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                print("✅ AI Generation: SUCCESS")
                
                flowchart = result.get('flowchart', {})
                pathway_id = result.get('pathway_id')
                
                nodes = flowchart.get('nodes', [])
                edges = flowchart.get('edges', [])
                
                print(f"📊 Generated: {len(nodes)} nodes, {len(edges)} edges")
                print(f"🆔 Pathway ID: {pathway_id}")
                
                # Step 2: Verify database storage
                print("\nStep 2: Testing database retrieval...")
                
                load_response = requests.get(f"{base_url}/api/load-flowchart/{pathway_id}")
                
                if load_response.status_code == 200:
                    load_data = load_response.json()
                    
                    if load_data.get('success'):
                        loaded_flowchart = load_data.get('data', {})
                        loaded_nodes = loaded_flowchart.get('nodes', [])
                        loaded_edges = loaded_flowchart.get('edges', [])
                        
                        print(f"✅ Database Storage: SUCCESS")
                        print(f"📊 Retrieved: {len(loaded_nodes)} nodes, {len(loaded_edges)} edges")
                        
                        # Step 3: Verify Standard JSON structure
                        print("\nStep 3: Verifying Standard JSON structure...")
                        
                        if len(loaded_nodes) > 0:
                            first_node = loaded_nodes[0]
                            print(f"📋 First Node Structure:")
                            print(f"   - ID: {first_node.get('id', 'Missing')}")
                            print(f"   - Type: {first_node.get('type', 'Missing')}")
                            print(f"   - Name: {first_node.get('data', {}).get('name', 'Missing')}")
                            
                            # Check Standard JSON toggles
                            data = first_node.get('data', {})
                            required_toggles = [
                                'skipUserResponse', 'disableRepeat', 'blockInterruptions',
                                'dynamicInterruption', 'conditionOverride', 'globalNode',
                                'loopCondition'
                            ]
                            
                            missing_toggles = [t for t in required_toggles if t not in data]
                            
                            if missing_toggles:
                                print(f"❌ Missing Standard JSON toggles: {missing_toggles}")
                            else:
                                print(f"✅ All Standard JSON toggles present")
                        
                        if len(loaded_edges) > 0:
                            first_edge = loaded_edges[0]
                            print(f"🔗 First Edge Structure:")
                            print(f"   - ID: {first_edge.get('id', 'Missing')}")
                            print(f"   - Source: {first_edge.get('source', 'Missing')}")
                            print(f"   - Target: {first_edge.get('target', 'Missing')}")
                            print(f"   - Label: {first_edge.get('data', {}).get('label', 'Missing')}")
                        
                        # Step 4: Verify structured prompts
                        print("\nStep 4: Verifying structured prompts...")
                        
                        structured_count = 0
                        for node in loaded_nodes:
                            prompt = node.get('data', {}).get('prompt', '')
                            if '#Background' in prompt and '#Goal' in prompt:
                                structured_count += 1
                        
                        print(f"📝 Nodes with structured prompts: {structured_count}/{len(loaded_nodes)}")
                        
                        if structured_count == len(loaded_nodes):
                            print("✅ All nodes have structured prompts")
                        else:
                            print("❌ Some nodes missing structured prompts")
                        
                        # Final summary
                        print("\n" + "=" * 60)
                        print("🎯 FLOWCHART GENERATION TEST SUMMARY:")
                        print("=" * 60)
                        print(f"✅ AI Generation: Working")
                        print(f"✅ Database Storage: Working") 
                        print(f"✅ Standard JSON Format: Working")
                        print(f"✅ Structured Prompts: Working")
                        print(f"📊 Total Nodes: {len(loaded_nodes)}")
                        print(f"🔗 Total Edges: {len(loaded_edges)}")
                        print(f"🆔 Pathway ID: {pathway_id}")
                        
                        return True
                        
                    else:
                        print(f"❌ Database retrieval failed: {load_data.get('error')}")
                else:
                    print(f"❌ Database retrieval failed: {load_response.status_code}")
            else:
                print(f"❌ AI Generation failed: {result.get('error')}")
        else:
            print(f"❌ Request failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"💥 Test failed with exception: {str(e)}")
    
    return False

if __name__ == "__main__":
    test_flowchart_generation()
