
#!/usr/bin/env python3
"""
Execute broadcast campaigns by sending WhatsApp messages to contact lists.
"""

import os
import sys
import time
import json
import requests
from datetime import datetime, timedelta
from flask import current_app

# Add the current directory to Python path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def execute_broadcast(broadcast_id, contact_list):
    """Execute a broadcast campaign for a list of contacts."""
    from app import app, db
    from models import Broadcast, WhatsAppTemplate
    
    with app.app_context():
        try:
            # Get broadcast details
            broadcast = db.session.query(Broadcast).filter_by(id=broadcast_id).first()
            if not broadcast:
                print(f"❌ Broadcast {broadcast_id} not found")
                return False

            if broadcast.status != 'active':
                print(f"❌ Broadcast {broadcast_id} is not in active status (current: {broadcast.status})")
                return False

            print(f"🚀 Starting broadcast: {broadcast.name}")
            print(f"📋 Templates: {len(broadcast.templates or [])}")
            print(f"👥 Contacts: {len(contact_list)}")
            print(f"🏢 Using WABA ID: {broadcast.waba_id}")

            # Validate WABA and templates exist before starting
            if not validate_waba_templates(broadcast.waba_id, broadcast.templates):
                print("❌ Template validation failed, aborting broadcast")
                broadcast.status = 'failed'
                db.session.commit()
                return False

            # Execute each template with delays
            templates = broadcast.templates or []
            if not templates:
                print("❌ No templates found in broadcast")
                broadcast.status = 'failed'
                db.session.commit()
                return False

            for i, template_config in enumerate(templates):
                # Handle different template config formats
                if isinstance(template_config, dict):
                    template_id = template_config.get('templateId') or template_config.get('id')
                    delay_minutes = template_config.get('delay', 0)
                else:
                    # If template_config is just an ID
                    template_id = template_config
                    delay_minutes = 0
                
                # Get template details from database
                template = db.session.query(WhatsAppTemplate).filter_by(id=template_id).first()
                if not template:
                    print(f"⚠️  Template {template_id} not found, skipping")
                    continue

                print(f"📤 Sending template {i+1}/{len(templates)}: {template.name}")

                # Get variable mapping for this template
                variable_map = template_config.get('variable_map') if isinstance(template_config, dict) else None
                
                # Send to all contacts
                success_count = 0
                for contact_item in contact_list:
                    try:
                        # Handle both phone number strings and contact dictionaries/objects
                        if isinstance(contact_item, str):
                            contact_phone = contact_item
                            contact_data = None
                        elif isinstance(contact_item, dict):
                            # Handle serialized contact data from API
                            contact_phone = contact_item.get('phone_number', str(contact_item))
                            contact_data = contact_item
                        else:
                            # Handle contact objects (if any are still passed)
                            contact_phone = getattr(contact_item, 'phone_number', str(contact_item))
                            contact_data = contact_item
                        
                        success = send_template_message(contact_phone, template, broadcast.waba_id, contact_data, variable_map)
                        if success:
                            print(f"✅ Sent to {contact_phone}")
                            success_count += 1
                        else:
                            print(f"❌ Failed to send to {contact_phone}")
                        
                        # Small delay between sends to avoid rate limits
                        time.sleep(2)
                        
                    except Exception as e:
                        print(f"❌ Error sending to {contact_item}: {str(e)}")

                print(f"📊 Template {template.name}: {success_count}/{len(contact_list)} successful sends")

                # Wait for the specified delay before next template
                if delay_minutes > 0 and i < len(templates) - 1:
                    print(f"⏱️  Waiting {delay_minutes} minutes before next template...")
                    time.sleep(delay_minutes * 60)

            # Mark broadcast as completed
            broadcast.status = 'completed'
            broadcast.completed_at = datetime.utcnow()
            db.session.commit()

            print(f"✅ Broadcast '{broadcast.name}' completed successfully!")
            return True

        except Exception as e:
            print(f"❌ Error executing broadcast: {str(e)}")
            # Mark broadcast as failed
            try:
                if 'broadcast' in locals():
                    broadcast.status = 'failed'
                    db.session.commit()
            except:
                pass
            return False

def validate_waba_templates(waba_id, template_configs):
    """Validate that templates exist in the specified WABA."""
    try:
        access_token = os.environ.get('META_ACCESS_TOKEN')
        if not access_token:
            print("❌ No access token available for validation")
            return False
        
        # Ensure we're using the correct WABA ID (Blink AI)
        if not waba_id:
            waba_id = os.environ.get('WABA_ID_2') or os.environ.get('WABA_ID')
        
        # Check if we're using Blink AI WABA
        blink_ai_label = " (Blink AI)" if waba_id == os.environ.get('WABA_ID_2') else ""
        print(f"🔍 Validating templates in WABA: {waba_id}{blink_ai_label}")
        
        # Fetch all templates from the WABA
        url = f"https://graph.facebook.com/v19.0/{waba_id}/message_templates"
        params = {'access_token': access_token, 'limit': 100}
        response = requests.get(url, params=params, timeout=15)
        
        if response.status_code != 200:
            print(f"❌ Failed to fetch templates: {response.status_code} - {response.text}")
            return False
        
        data = response.json()
        available_templates = {t.get('name'): t for t in data.get('data', [])}
        
        print(f"📋 Found {len(available_templates)} templates in WABA")
        
        # Check each template in the broadcast
        missing_templates = []
        for template_config in template_configs or []:
            template_name = None
            if isinstance(template_config, dict):
                template_name = template_config.get('name')
            elif hasattr(template_config, 'name'):
                template_name = template_config.name
            
            if template_name and template_name not in available_templates:
                missing_templates.append(template_name)
            elif template_name:
                template_status = available_templates[template_name].get('status')
                print(f"✅ Template '{template_name}' found with status: {template_status}")
        
        if missing_templates:
            print(f"❌ Missing templates in WABA {waba_id}: {missing_templates}")
            print("Available templates:")
            for name in list(available_templates.keys())[:10]:
                print(f"   - {name} ({available_templates[name].get('status')})")
            return False
        
        print("✅ All templates validated successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error validating templates: {str(e)}")
        return False

def first_str(x):
    """Helper function to unwrap nested lists until we get a string."""
    if isinstance(x, str):
        return x
    if isinstance(x, list) and x:
        return first_str(x[0])
    return ' '

def send_template_message(phone_number, template, waba_id, contact_data=None, variable_map=None):
    """Send a WhatsApp template message to a phone number with variable mapping."""
    try:
        access_token = os.environ.get('META_ACCESS_TOKEN')
        phone_number_id = os.environ.get('PHONE_NUMBER_ID_2') or os.environ.get('PHONE_NUMBER_ID')  # Prefer Blink AI
        
        # Use the WABA ID from environment if not provided - prefer Blink AI
        if not waba_id:
            waba_id = os.environ.get('WABA_ID_2') or os.environ.get('WABA_ID')
        
        if not access_token or not phone_number_id:
            print("❌ Missing META_ACCESS_TOKEN or PHONE_NUMBER_ID")
            print(f"Current WABA_ID: {waba_id}")
            print(f"Current PHONE_NUMBER_ID: {phone_number_id}")
            return False
        
        print(f"📤 Using WABA ID: {waba_id}")
        print(f"📱 Using Phone Number ID: {phone_number_id}")

        # Clean phone number (remove any non-numeric characters except +)
        clean_phone = phone_number.strip()
        if not clean_phone.startswith('+'):
            clean_phone = '+' + clean_phone

        url = f"https://graph.facebook.com/v19.0/{phone_number_id}/messages"
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }

        payload = {
            'messaging_product': 'whatsapp',
            'to': clean_phone,
            'type': 'template',
            'template': {
                'name': template.name,
                'language': {
                    'code': template.language or 'en'
                }
            }
        }

        # Handle template components with variable mapping
        components_to_add = []
        has_variables = False
        
        if hasattr(template, 'components') and template.components:
            try:
                # Parse components if they're stored as JSON string
                if isinstance(template.components, str):
                    components = json.loads(template.components)
                else:
                    components = template.components
                
                # Check if components exist and are valid
                if components and isinstance(components, list):
                    import re
                    
                    for comp in components:
                        if isinstance(comp, dict):
                            comp_type = comp.get('type', '').upper()
                            
                            # Get text content from component
                            text_content = comp.get('text', '')
                            
                            # If no direct text, check in example structure
                            if not text_content and comp.get('example'):
                                if comp_type == 'BODY' and comp['example'].get('body_text'):
                                    text_content = first_str(comp['example']['body_text'])
                                elif comp_type == 'HEADER' and comp['example'].get('header_text'):
                                    text_content = first_str(comp['example']['header_text'])
                            
                            # Detect placeholders like {{1}}, {{2}}, etc.
                            if text_content and '{{' in text_content and '}}' in text_content:
                                placeholder_matches = re.findall(r'\{\{(\d+)\}\}', text_content)
                                if placeholder_matches:
                                    has_variables = True
                                    # Get unique placeholders and sort them
                                    unique_placeholders = sorted(set(int(match) for match in placeholder_matches))
                                    
                                    # Build parameters using variable mapping and contact data
                                    parameters = []
                                    for placeholder_num in unique_placeholders:
                                        param_value = get_parameter_value(placeholder_num, variable_map, contact_data, clean_phone)
                                        parameters.append({"type": "text", "text": param_value})
                                    
                                    if comp_type == 'BODY':
                                        components_to_add.append({
                                            "type": "body",
                                            "parameters": parameters
                                        })
                                        print(f"📝 Template '{template.name}' BODY has placeholders: {unique_placeholders} with values: {[p['text'] for p in parameters]}")
                                    
                                    elif comp_type == 'HEADER':
                                        components_to_add.append({
                                            "type": "header", 
                                            "parameters": parameters
                                        })
                                        print(f"📝 Template '{template.name}' HEADER has placeholders: {unique_placeholders} with values: {[p['text'] for p in parameters]}")
                    
                    # Add components if variables were found
                    if has_variables and components_to_add:
                        payload['template']['components'] = components_to_add
                        print(f"📝 Template '{template.name}' has {len(components_to_add)} components with variables")
                    else:
                        print(f"📝 Template '{template.name}' is static, no components needed")
                        
            except (json.JSONDecodeError, TypeError, KeyError) as comp_error:
                print(f"⚠️  Error processing template components: {comp_error}")
                # Continue without components for static templates

        print(f"📱 Sending template '{template.name}' to {clean_phone}")
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        
        if response.status_code == 200:
            return True
        else:
            print(f"❌ WhatsApp API error: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error sending template message: {str(e)}")
        return False


def get_parameter_value(placeholder_num, variable_map, contact_data, phone_number):
    """Get the parameter value for a specific placeholder number."""
    try:
        # Convert placeholder number to string for lookup
        placeholder_key = str(placeholder_num)
        
        # Check if we have variable mapping for this placeholder
        if variable_map and placeholder_key in variable_map:
            mapping = variable_map[placeholder_key]
            mapping_type = mapping.get('type')
            mapping_value = mapping.get('value')
            
            if mapping_type == 'fixed' and mapping_value:
                return str(mapping_value)
            elif mapping_type == 'column' and mapping_value and contact_data:
                # Handle dictionary contact data (serialized from API)
                if isinstance(contact_data, dict):
                    if mapping_value == 'name':
                        return str(contact_data.get('name', 'there')) if contact_data.get('name') else "there"
                    elif mapping_value in ['phone_number', 'phone']:
                        return str(contact_data.get('phone_number', phone_number)) if contact_data.get('phone_number') else phone_number
                    # Handle attributes from contact data
                    elif contact_data.get('attributes'):
                        attributes = contact_data.get('attributes')
                        if isinstance(attributes, dict) and mapping_value in attributes:
                            attr_value = attributes[mapping_value]
                            return str(attr_value) if attr_value else "there"
                        elif isinstance(attributes, str):
                            # Try to parse as JSON if it's stored as string
                            try:
                                import json
                                parsed_attrs = json.loads(attributes)
                                if mapping_value in parsed_attrs:
                                    attr_value = parsed_attrs[mapping_value]
                                    return str(attr_value) if attr_value else "there"
                            except (json.JSONDecodeError, TypeError):
                                pass
                # Handle object contact data (SQLAlchemy objects)
                else:
                    if mapping_value == 'name' and hasattr(contact_data, 'name'):
                        return str(contact_data.name) if contact_data.name else "there"
                    elif mapping_value == 'phone_number' and hasattr(contact_data, 'phone_number'):
                        return str(contact_data.phone_number) if contact_data.phone_number else phone_number
                    elif mapping_value in ['phone_number', 'phone'] and phone_number:
                        return phone_number
                    # Handle attributes from contact.attributes JSON
                    elif hasattr(contact_data, 'attributes') and contact_data.attributes:
                        attributes = contact_data.attributes
                        if isinstance(attributes, dict) and mapping_value in attributes:
                            attr_value = attributes[mapping_value]
                            return str(attr_value) if attr_value else "there"
                        elif isinstance(attributes, str):
                            # Try to parse as JSON if it's stored as string
                            try:
                                import json
                                parsed_attrs = json.loads(attributes)
                                if mapping_value in parsed_attrs:
                                    attr_value = parsed_attrs[mapping_value]
                                    return str(attr_value) if attr_value else "there"
                            except (json.JSONDecodeError, TypeError):
                                pass
        
        # Fallback for missing or invalid mapping
        print(f"⚠️  No valid mapping found for placeholder {placeholder_num}, using fallback 'there'")
        return "there"
        
    except Exception as e:
        print(f"❌ Error getting parameter value for placeholder {placeholder_num}: {str(e)}")
        return "there"

if __name__ == "__main__":
    # Example usage
    sample_contacts = [
        "+1234567890",  # Replace with real test numbers
        "+0987654321"
    ]
    
    broadcast_id = input("Enter broadcast ID to execute: ").strip()
    if broadcast_id:
        execute_broadcast(int(broadcast_id), sample_contacts)
