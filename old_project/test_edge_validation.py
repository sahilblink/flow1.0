#!/usr/bin/env python3

# Test script to verify edge validation logic
import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import validate_and_fix_flowchart_edges

# Test data that matches what the frontend sends
test_flowchart = {
    "nodes": [
        {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "type": "Default",
            "position": {"x": 880, "y": 200},
            "data": {
                "name": "Welcome to Fitness Studio!",
                "prompt": "Hi there! Welcome to our fitness studio. We're here to help you achieve your fitness goals. What brings you here today?",
                "backgroundColor": "rgb(34, 197, 94)",
                "color": "white"
            }
        },
        {
            "id": "550e8400-e29b-41d4-a716-446655440001",
            "type": "Default", 
            "position": {"x": 880, "y": 340},
            "data": {
                "name": "What's your fitness level?",
                "prompt": "To help us create the perfect workout plan for you, could you tell us about your current fitness level?",
                "backgroundColor": "rgb(59, 130, 246)",
                "color": "white"
            }
        }
    ],
    "edges": [
        {
            "id": "reactflow__edge-550e8400-e29b-41d4-a716-446655440000-550e8400-e29b-41d4-a716-446655440001",
            "source": "550e8400-e29b-41d4-a716-446655440000",
            "target": "550e8400-e29b-41d4-a716-446655440001",
            "type": "custom",
            "data": {
                "label": "Get Started",
                "description": "Initial pathway to assessment",
                "alwaysPick": True,
                "condition": [],
                "isHighlighted": False
            }
        }
    ]
}

print("Testing edge validation with sample data...")
print(f"Input: {len(test_flowchart['nodes'])} nodes, {len(test_flowchart['edges'])} edges")

# Run validation
result = validate_and_fix_flowchart_edges(test_flowchart)

print(f"Output: {len(result['nodes'])} nodes, {len(result['edges'])} edges")
print(f"Nodes preserved: {len(result['nodes']) == len(test_flowchart['nodes'])}")
print(f"Edges preserved: {len(result['edges']) == len(test_flowchart['edges'])}")

if result['edges']:
    print(f"First edge: {result['edges'][0]}")
else:
    print("No edges in result!")

if len(result['edges']) != len(test_flowchart['edges']):
    print("❌ Edge validation failed!")
    print(f"Expected {len(test_flowchart['edges'])} edges, got {len(result['edges'])}")
else:
    print("✅ Edge validation passed!")