#!/usr/bin/env python3
"""
Extract and import flowchart JSON from CSV to database
"""
import json
import csv

def extract_restaurant_flowchart():
    """Extract the restaurant flowchart JSON from CSV and display for manual import"""
    
    csv_file_path = 'csv_data/flowchart_templates.csv'
    restaurant_id = '886765b2-eceb-4516-9876-e304b9d39832'
    
    print(f"Reading flowchart data from {csv_file_path}...")
    
    with open(csv_file_path, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            if row['id'] == restaurant_id:
                flowchart_json_str = row['flowchart_json']
                
                # Parse and validate JSON
                try:
                    flowchart_data = json.loads(flowchart_json_str)
                    nodes_count = len(flowchart_data.get('nodes', []))
                    edges_count = len(flowchart_data.get('edges', []))
                    
                    print(f"Found restaurant flowchart: {nodes_count} nodes, {edges_count} edges")
                    print("\nFormatted JSON for SQL update:")
                    print("=" * 50)
                    
                    # Format JSON for SQL (escape single quotes)
                    sql_safe_json = flowchart_json_str.replace("'", "''")
                    
                    print(f"UPDATE flowchart_templates")
                    print(f"SET flowchart_json = '{sql_safe_json}'")
                    print(f"WHERE id = '{restaurant_id}';")
                    
                    print("=" * 50)
                    print(f"✅ Restaurant flowchart has {nodes_count} nodes and {edges_count} edges")
                    
                    # Also write to a file for easy copy-paste
                    with open('restaurant_flowchart_update.sql', 'w', encoding='utf-8') as sql_file:
                        sql_file.write(f"-- Update restaurant flowchart with complete data\n")
                        sql_file.write(f"UPDATE flowchart_templates\n")
                        sql_file.write(f"SET flowchart_json = '{sql_safe_json}'\n")
                        sql_file.write(f"WHERE id = '{restaurant_id}';\n")
                    
                    print("SQL update saved to: restaurant_flowchart_update.sql")
                    return
                    
                except json.JSONDecodeError as e:
                    print(f"❌ Invalid JSON: {e}")
                    return
                except Exception as e:
                    print(f"❌ Error: {e}")
                    return
    
    print(f"❌ Restaurant flowchart {restaurant_id} not found in CSV")

if __name__ == "__main__":
    extract_restaurant_flowchart()