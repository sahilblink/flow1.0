"""
WhatsApp Services
Business logic for WhatsApp Business API integration
"""
import json
import os
import requests
from datetime import datetime
from flask import current_app, session, jsonify
from app.extensions import db
from app.models import ChatLog, WhatsAppTemplate

def verify_webhook(request):
    """Verify WhatsApp webhook"""
    try:
        verify_token = current_app.config.get('VERIFY_TOKEN')
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')
        
        if mode == 'subscribe' and token == verify_token:
            current_app.logger.info("✅ Webhook verified successfully")
            return challenge
        else:
            current_app.logger.warning("❌ Webhook verification failed")
            return 'Invalid verify token', 403
            
    except Exception as e:
        current_app.logger.error(f"❌ Webhook verification error: {str(e)}")
        return 'Verification failed', 500

def process_webhook(request):
    """Process incoming WhatsApp webhook"""
    try:
        data = request.get_json()
        current_app.logger.info(f"📱 Webhook received: {json.dumps(data, indent=2)}")
        
        # Process webhook entries
        if 'entry' in data:
            for entry in data['entry']:
                process_webhook_entry(entry)
        
        return jsonify({'status': 'success'}), 200
        
    except Exception as e:
        current_app.logger.error(f"❌ Webhook processing error: {str(e)}")
        return jsonify({'error': str(e)}), 500

def process_webhook_entry(entry):
    """Process individual webhook entry"""
    try:
        if 'changes' in entry:
            for change in entry['changes']:
                if change.get('field') == 'messages':
                    # Add WABA ID to the message data for proper tracking
                    message_value = change['value']
                    message_value['waba_id'] = entry.get('id', '')
                    process_message_change(message_value)
                elif change.get('field') == 'message_template_status_update':
                    process_template_status_update(change['value'])
                    
    except Exception as e:
        current_app.logger.error(f"❌ Webhook entry processing error: {str(e)}")

def process_message_change(message_data):
    """Process message changes from webhook"""
    try:
        # Extract messages
        messages = message_data.get('messages', [])
        
        for message in messages:
            save_incoming_message(message, message_data)
            
        # Process statuses
        statuses = message_data.get('statuses', [])
        for status in statuses:
            process_message_status(status)
            
    except Exception as e:
        current_app.logger.error(f"❌ Message change processing error: {str(e)}")

def get_active_waba_id():
    """Get active WABA ID from session - standardized to only use session['waba_id']"""
    try:
        from app.models import WhatsAppBusinessAccount, BusinessManagerAccount
        
        user_id = session.get('user_id')
        if not user_id:
            return None
            
        # Only check session['waba_id'] - standardized approach
        session_waba_id = session.get('waba_id')
                
        if session_waba_id:
            # Verify it exists for this user using the same query pattern as other routes
            waba = WhatsAppBusinessAccount.query.join(
                BusinessManagerAccount
            ).filter(
                WhatsAppBusinessAccount.waba_id == session_waba_id,
                BusinessManagerAccount.user_id == user_id
            ).first()
            
            if waba:
                current_app.logger.info(f"Using session WABA: {session_waba_id}")
                return session_waba_id
            else:
                # Clean up invalid WABA from session
                current_app.logger.warning(f"⚠️ Invalid WABA {session_waba_id} in session, cleaning up")
                session.pop('waba_id', None)
        
        # Fallback: get first available WABA for user and set it in session
        waba = WhatsAppBusinessAccount.query.join(
            BusinessManagerAccount
        ).filter(
            BusinessManagerAccount.user_id == user_id
        ).first()
        
        if waba:
            # Set default WABA in session for persistence
            session['waba_id'] = waba.waba_id
            current_app.logger.info(f"Set default WABA in session: {waba.waba_id}")
            return waba.waba_id
            
        return None
        
    except Exception as e:
        current_app.logger.error(f"❌ Error getting active WABA ID: {str(e)}")
        return None

def get_current_waba_phone_number():
    """Get the phone number for the current WABA"""
    try:
        from app.models import PhoneNumber, WhatsAppBusinessAccount
        
        # Get active WABA ID from session or default
        active_waba_id = get_active_waba_id()
        if not active_waba_id:
            return None
            
        current_app.logger.info(f"🔍 Looking for phone number for WABA: {active_waba_id}")
        
        # First get the WABA record to get the waba_internal_id
        waba_record = WhatsAppBusinessAccount.query.filter_by(waba_id=active_waba_id).first()
        if not waba_record:
            current_app.logger.error(f"❌ No WABA record found for waba_id: {active_waba_id}")
            return None
        
        # Find phone number using the waba_internal_id
        phone_record = PhoneNumber.query.filter_by(waba_internal_id=waba_record.waba_internal_id).first()
        
        if phone_record:
            current_app.logger.info(f"✅ Found phone number: {phone_record.display_phone_number}")
            return phone_record.display_phone_number
        
        current_app.logger.warning(f"⚠️ No phone number found for WABA {active_waba_id}")
        return None
        
    except Exception as e:
        current_app.logger.error(f"❌ Error getting WABA phone number: {str(e)}")
        return None

def save_incoming_message(message, message_data, node_id=None, flowchart_id=None):
    """Save incoming message to database and trigger flowchart processing"""
    try:
        from_number = message.get('from', '')
        message_text = message.get('text', {}).get('body', '')
        message_type = message.get('type', 'text')
        webhook_id = message.get('id', '')
        
        # Extract the correct WABA ID from webhook data structure
        # WABA ID is in the entry[0].id field, not in metadata
        waba_id = None
        if isinstance(message_data, dict):
            # Check if this is from the parent webhook data structure
            if 'entry' in message_data:
                entry = message_data.get('entry', [{}])[0]
                waba_id = entry.get('id', '')
            else:
                # Check if WABA ID is passed in the message_data itself
                waba_id = message_data.get('waba_id', '')
        
        if not waba_id:
            current_app.logger.error(f"❌ Could not extract WABA ID from webhook data: {message_data}")
            # Try to get from session as fallback
            waba_id = get_active_waba_id()
        
        current_app.logger.info(f"📥 Extracted WABA ID: {waba_id} for incoming message")
        
        # Get the actual receiving phone number (not WABA ID)
        receiving_phone_data = detect_receiving_phone_number(message_data)
        receiving_phone_number = receiving_phone_data[2] if receiving_phone_data else waba_id
        
        # Create chat log entry with proper phone numbers and flowchart metadata
        chat_log = ChatLog(
            from_number=from_number,
            to_number=receiving_phone_number,  # Actual phone number, not WABA ID
            message=message_text,
            message_type=message_type,
            role='user',
            waba_id=waba_id,  # Now contains the actual WABA ID from entry.id
            webhook_id=webhook_id,
            node_id=node_id,
            flowchart_id=flowchart_id,
            response_type='user_input',
            timestamp=datetime.utcnow()
        )
        
        db.session.add(chat_log)
        db.session.commit()
        
        current_app.logger.info(f"💬 Saved message: {from_number} -> {message_text[:50]}")
        
        # Process message through flowchart system
        if message_text and message_type == 'text':
            process_whatsapp_message(from_number, message_text, message_data)
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Save message error: {str(e)}")

def process_message_status(status):
    """Process message delivery status"""
    try:
        message_id = status.get('id', '')
        status_type = status.get('status', '')
        
        current_app.logger.info(f"📊 Message status: {message_id} -> {status_type}")
        
    except Exception as e:
        current_app.logger.error(f"❌ Status processing error: {str(e)}")

def send_message(phone_number, message_text, sender_phone_number_id=None, node_id=None, flowchart_id=None, response_type='dynamic'):
    """Send WhatsApp message using the correct phone_number_id"""
    try:
        access_token = current_app.config.get('META_ACCESS_TOKEN')
        
        # Use the provided phone_number_id or fall back to config
        phone_number_id = sender_phone_number_id or current_app.config.get('PHONE_NUMBER_ID')
        
        current_app.logger.info(f"📤 SENDING MESSAGE: Using phone_number_id {phone_number_id} to send to {phone_number}")
        
        if not access_token or access_token == 'YOUR_FRESH_TOKEN_HERE':
            return {'success': False, 'error': 'Access token not configured'}
        
        if not phone_number_id:
            return {'success': False, 'error': 'Phone number ID not provided'}
        
        url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
        
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_number,
            "text": {"body": message_text}
        }
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        current_app.logger.info(f"📤 SENDING TO API: POST {url}")
        response = requests.post(url, json=payload, headers=headers)
        result = response.json()
        
        if response.status_code == 200:
            # Pass phone_number_id context to save_outgoing_message for WABA mapping
            save_outgoing_message._current_phone_id = phone_number_id
            
            # Save outgoing message with flowchart metadata
            save_outgoing_message(
                phone_number, 
                message_text, 
                result,
                node_id=node_id,
                flowchart_id=flowchart_id,
                response_type=response_type
            )
            
            # Clean up context
            save_outgoing_message._current_phone_id = None
            current_app.logger.info(f"✅ Message sent to {phone_number} from phone_number_id {phone_number_id}")
            return {'success': True, 'data': result}
        else:
            current_app.logger.error(f"❌ Send message failed: {result}")
            return {'success': False, 'error': result}
            
    except Exception as e:
        current_app.logger.error(f"❌ Send message error: {str(e)}")
        return {'success': False, 'error': str(e)}

def get_waba_phone_numbers(access_token, waba_id):
    """Get all phone numbers currently registered in a WABA"""
    try:
        import requests
        url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
        params = {'access_token': access_token}

        current_app.logger.info(f"Fetching phone numbers for WABA {waba_id}")
        response = requests.get(url, params=params)

        if response.status_code == 200:
            data = response.json()
            phone_numbers = data.get('data', [])

            current_app.logger.info(
                f"Found {len(phone_numbers)} phone numbers for WABA {waba_id}")

            return phone_numbers
        else:
            current_app.logger.error(
                f"❌ Error fetching phone numbers: {response.status_code} - {response.text}")
            return []

    except Exception as e:
        current_app.logger.error(f"❌ Exception getting phone numbers: {str(e)}")
        return []



def validate_user_waba_access(waba_id):
    """Validate that the user has access to the specified WABA"""
    try:
        from flask import session
        if not waba_id:
            return False

        # Get current user_id from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            current_app.logger.warning("No user logged in for WABA access validation")
            return False

        # Keep user_id as string - no UUID object conversion
        if not isinstance(current_user_id, str):
            current_user_id = str(current_user_id)

        # Check if WABA exists in user's Business Manager accounts
        from app.models import WhatsAppBusinessAccount, BusinessManagerAccount
        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                WhatsAppBusinessAccount.waba_id == waba_id,
                BusinessManagerAccount.user_id == current_user_id
            ).first()

        return waba is not None

    except Exception as e:
        current_app.logger.error(f"❌ Error validating WABA access: {str(e)}")
        return False



def save_outgoing_message(phone_number, message_text, api_result, node_id=None, flowchart_id=None, response_type='dynamic'):
    """Save outgoing message to database with flowchart metadata"""
    try:
        # Map the phone_number_id used for sending to the correct WABA ID
        from app.models import PhoneNumber, WhatsAppBusinessAccount
        
        # Get the phone_number_id from the context of send_message call
        # This should be passed down from the calling function
        phone_number_id = getattr(save_outgoing_message, '_current_phone_id', None)
        
        waba_id = None
        sender_phone = None
        
        if phone_number_id:
            # Find the WABA that owns this phone_number_id
            phone_record = PhoneNumber.query.filter_by(phone_number_id=phone_number_id).first()
            if phone_record and phone_record.waba:
                waba_id = phone_record.waba.waba_id
                sender_phone = phone_record.display_phone_number
                current_app.logger.info(f"📤 Found WABA {waba_id} for phone_number_id {phone_number_id}")
        
        # Fallback to session-based approach if mapping failed
        if not waba_id:
            waba_id = get_active_waba_id()
            sender_phone = get_current_waba_phone_number()
            current_app.logger.warning(f"⚠️ Using session fallback WABA: {waba_id}")
        
        # Final fallback for sender phone
        if not sender_phone:
            sender_phone = waba_id or "SYSTEM"
        
        # If sender_phone is None or still a WABA ID, use a fallback
        if not sender_phone or (sender_phone and len(sender_phone) > 15):
            # Use the display phone number from active WABA or fallback
            from app.models import WhatsAppBusinessAccount, PhoneNumber
            if active_waba_id:
                waba_record = WhatsAppBusinessAccount.query.filter_by(waba_id=active_waba_id).first()
                if waba_record:
                    phone_record = PhoneNumber.query.filter_by(
                        waba_internal_id=waba_record.waba_internal_id
                    ).first()
                    if phone_record:
                        sender_phone = phone_record.display_phone_number
            
            # Final fallback if we still don't have a valid phone
            if not sender_phone or len(sender_phone) > 15:
                sender_phone = "SYSTEM"  # Use a recognizable system identifier
        
        message_id = api_result.get('messages', [{}])[0].get('id', '')
        
        chat_log = ChatLog(
            from_number=sender_phone,  # Use actual phone number, not WABA ID
            to_number=phone_number,
            message=message_text,
            message_type='text',
            role='bot',
            waba_id=waba_id,  # Use the correctly mapped waba_id
            webhook_id=message_id,
            node_id=node_id,
            flowchart_id=flowchart_id,
            response_type=response_type,
            timestamp=datetime.utcnow()
        )
        
        db.session.add(chat_log)
        db.session.commit()
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Save outgoing message error: {str(e)}")

def get_waba_options_for_user(user_id):
    """Get WABA options for user from synced data"""
    try:
        from app.models import WhatsAppBusinessAccount, PhoneNumber
        
        if not user_id:
            current_app.logger.warning("No user_id provided to get_waba_options_for_user")
            return []
            
        # Query WhatsApp Business Accounts for user
        wabas = WhatsAppBusinessAccount.query.filter_by(user_id=user_id).all()
        
        options = []
        for waba in wabas:
            # Get primary phone number for this WABA
            phone_number = waba.phone_number or "No Phone"
            if not phone_number or phone_number == "No Phone":
                # Try to get from phone_numbers table
                phone_record = PhoneNumber.query.filter_by(waba_internal_id=waba.waba_internal_id).first()
                if phone_record:
                    phone_number = phone_record.display_phone_number or "No Phone"
            
            display_name = f"{waba.name}"
            if waba.business_name and waba.business_name != waba.name:
                display_name = f"{waba.business_name} - {waba.name}"
            
            options.append({
                'waba_id': waba.waba_id,
                'name': waba.name,
                'business_name': waba.business_name or waba.name,
                'phone_number': phone_number,
                'display_name': display_name,
                'status': 'active'  # WABAs are active if they're in our database
            })
        
        current_app.logger.info(f"✅ Found {len(options)} WABA options for user {user_id}")
        return options
        
    except Exception as e:
        current_app.logger.error(f"❌ Error getting WABA options: {str(e)}")
        return []



def get_business_manager_data_from_db(user_id):
    """Get business manager data from database"""
    try:
        from app.models import BusinessAccount
        
        if not user_id:
            return []
            
        accounts = BusinessAccount.query.filter_by(user_id=user_id).all()
        
        business_data = []
        for account in accounts:
            business_data.append({
                'id': account.waba_id,
                'name': account.name,
                'status': account.status,
                'phone_numbers': account.phone_numbers or [],
                'created_at': account.created_at
            })
        
        return business_data
    except Exception as e:
        current_app.logger.error(f"❌ Error getting business manager data: {str(e)}")
        return []

def detect_receiving_phone_number(webhook_data=None):
    """
    Detect which of our phone numbers received the message from webhook data
    Returns: (waba_internal_id, phone_number_id, display_phone_number) or None
    """
    try:
        from app.models import PhoneNumber
        
        # Log the webhook data structure for debugging
        current_app.logger.info(f"🔍 PHONE DETECTION: Analyzing webhook data: {webhook_data}")
        
        # Extract phone_number_id from webhook metadata
        receiving_phone_id = None
        if webhook_data and isinstance(webhook_data, dict):
            metadata = webhook_data.get('metadata', {})
            current_app.logger.info(f"🔍 PHONE DETECTION: Metadata found: {metadata}")
            
            # Try to get phone_number_id from metadata
            receiving_phone_id = metadata.get('phone_number_id')
            current_app.logger.info(f"🔍 PHONE DETECTION: Extracted phone_number_id: {receiving_phone_id}")
            
            if not receiving_phone_id:
                # Alternative: get from display_phone_number_id (fallback field name)
                receiving_phone_id = metadata.get('display_phone_number_id')
                current_app.logger.info(f"🔍 PHONE DETECTION: Using display_phone_number_id: {receiving_phone_id}")
        else:
            current_app.logger.warning(f"⚠️ PHONE DETECTION: Invalid webhook_data structure: {type(webhook_data)}")
        
        if receiving_phone_id:
            # Convert to string to ensure consistent matching
            receiving_phone_id = str(receiving_phone_id)
            current_app.logger.info(f"🔍 PHONE DETECTION: Searching database for phone_number_id: {receiving_phone_id}")
            
            # Query our phone numbers table for this phone_number_id
            phone_record = PhoneNumber.query.filter_by(phone_number_id=receiving_phone_id).first()
            if phone_record:
                current_app.logger.info(f"✅ PHONE DETECTION SUCCESS: Found {phone_record.display_phone_number} (WABA ID: {phone_record.waba_internal_id})")
                return (phone_record.waba_internal_id, receiving_phone_id, phone_record.display_phone_number)
            else:
                current_app.logger.error(f"❌ PHONE DETECTION FAILED: No phone record found for phone_number_id: {receiving_phone_id}")
                current_app.logger.error(f"❌ Available phone numbers in database:")
                all_phones = PhoneNumber.query.all()
                for phone in all_phones:
                    current_app.logger.error(f"   - {phone.display_phone_number}: {phone.phone_number_id}")
                return None
        else:
            current_app.logger.error(f"❌ PHONE DETECTION FAILED: Could not extract phone_number_id from webhook metadata")
            current_app.logger.error(f"❌ Webhook data: {webhook_data}")
            return None
        
    except Exception as e:
        current_app.logger.error(f"❌ Error detecting receiving phone number: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return None

def get_flowchart_for_phone(waba_internal_id, display_phone_number):
    """Get active flowchart for specific phone number"""
    try:
        from app.models import FlowchartTemplate, WhatsAppBusinessAccount
        
        current_app.logger.info(f"🔍 Looking for flowchart with waba_internal_id: {waba_internal_id}")
        
        # First, get the waba_id (string) from waba_internal_id (integer)
        waba_record = WhatsAppBusinessAccount.query.filter_by(
            waba_internal_id=waba_internal_id
        ).first()
        
        if not waba_record:
            current_app.logger.error(f"❌ No WABA record found for waba_internal_id: {waba_internal_id}")
            return None
        
        waba_id_string = waba_record.waba_id
        current_app.logger.info(f"🔍 Found WABA string: {waba_id_string} for internal ID: {waba_internal_id}")
        
        # Get the most recent saved flowchart for this WABA
        flowchart = FlowchartTemplate.query.filter_by(
            waba_id=waba_id_string,
            is_saved=True
        ).order_by(FlowchartTemplate.updated_at.desc()).first()
        
        if flowchart:
            current_app.logger.info(f"✅ Found flowchart: {flowchart.name} for WABA {waba_id_string}")
        else:
            current_app.logger.warning(f"⚠️ No flowchart found for WABA {waba_id_string}")
        
        return flowchart
        
    except Exception as e:
        current_app.logger.error(f"❌ Error getting flowchart for phone: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return None

def process_whatsapp_message(from_number, message_text, webhook_data=None):
    """
    Complete WhatsApp message processing with phone-specific flowchart routing
    
    Features:
    - Detects which phone number received the message
    - Loads phone-specific flowchart from database  
    - Tracks conversation position using TestPathwayChatLog
    - Generates contextual AI responses using current node's prompt
    - Advances through flowchart based on edges
    - Uses correct phone_number_id for sending responses
    """
    current_app.logger.info(f"🚨 📱 PROCESS_WHATSAPP_MESSAGE STARTED for {from_number}")
    current_app.logger.info(f"📥 STEP 1: Detecting receiving phone number from webhook data")
    
    try:
        # Step 1: Detect which phone number received the message
        receiving_phone_data = detect_receiving_phone_number(webhook_data)
        if not receiving_phone_data:
            current_app.logger.error("❌ STEP 1 FAILED: Could not detect receiving phone number")
            current_app.logger.error(f"❌ This means the phone_number_id in webhook metadata doesn't match any phone in our database")
            current_app.logger.error(f"❌ Message processing cannot continue without proper phone detection")
            current_app.logger.error(f"❌ Webhook data structure: {webhook_data}")
            return
        
        waba_internal_id, phone_number_id, display_phone_number = receiving_phone_data
        current_app.logger.info(f"✅ STEP 1 SUCCESS: Message received on {display_phone_number} (WABA: {waba_internal_id})")
        current_app.logger.info(f"📥 STEP 2: Loading flowchart for WABA {waba_internal_id}")
        
        # Normalize sender phone number
        original_number = from_number
        if from_number and len(from_number) == 10 and from_number.isdigit():
            if not from_number.startswith(('91', '1')):
                from_number = '91' + from_number
                current_app.logger.info(f"📞 Normalized phone: {original_number} -> {from_number}")
        
        # Step 2: Load phone-specific flowchart from database
        active_flowchart = get_flowchart_for_phone(waba_internal_id, display_phone_number)
        if not active_flowchart:
            current_app.logger.error(f"❌ STEP 2 FAILED: No flowchart found for WABA {waba_internal_id}")
            return
        
        current_app.logger.info(f"✅ STEP 2 SUCCESS: Loaded flowchart '{active_flowchart.name}' (ID: {active_flowchart.id})")
        current_app.logger.info(f"📥 STEP 3: Parsing flowchart JSON data")
        
        # Step 3: Parse flowchart data
        try:
            flowchart_json = json.loads(active_flowchart.flowchart_json)
            nodes = flowchart_json.get("nodes", [])
            edges = flowchart_json.get("edges", [])
            current_app.logger.info(f"✅ STEP 3 SUCCESS: Flowchart has {len(nodes)} nodes and {len(edges)} edges")
            current_app.logger.info(f"📥 STEP 4: Getting conversation session for user {from_number}")
        except json.JSONDecodeError as e:
            current_app.logger.error(f"❌ STEP 3 FAILED: Invalid flowchart JSON: {str(e)}")
            return
        
        # Step 4: Get or create conversation session
        from app.models import TestPathwayChatLog
        
        # Find the last interaction for this user and flowchart
        last_interaction = TestPathwayChatLog.query.filter_by(
            phone_number=from_number,
            flowchart_id=active_flowchart.id
        ).order_by(TestPathwayChatLog.timestamp.desc()).first()
        
        # Determine current node
        current_node_id = None
        if last_interaction and last_interaction.node_id:
            # Get next node based on last interaction
            current_node_id = get_next_node_id(last_interaction.node_id, edges, message_text)
        else:
            # Start from first node (welcome node)
            start_nodes = [node for node in nodes if node.get('type') == 'welcome' or 
                          not any(edge['target'] == node['id'] for edge in edges)]
            if start_nodes:
                current_node_id = start_nodes[0]['id']
        
        if not current_node_id:
            current_app.logger.error("❌ STEP 4 FAILED: Could not determine current node")
            return
        
        # Find current node data
        current_node = next((node for node in nodes if node['id'] == current_node_id), None)
        if not current_node:
            current_app.logger.error(f"❌ STEP 4 FAILED: Node {current_node_id} not found in flowchart")
            return
        
        current_app.logger.info(f"✅ STEP 4 SUCCESS: Current node '{current_node.get('data', {}).get('label', 'Unknown')}' (ID: {current_node_id})")
        current_app.logger.info(f"📥 STEP 5: Generating AI response using node prompt")
        
        # Step 5: Generate AI response using node prompt
        node_data = current_node.get('data', {})
        node_prompt = node_data.get('prompt', '')
        
        if node_prompt:
            current_app.logger.info(f"🤖 Generating AI response with prompt length: {len(node_prompt)} chars")
            ai_response = generate_smart_reply(
                user_input=message_text,
                node_prompt=node_prompt,
                node_id=current_node_id,
                flowchart_id=active_flowchart.id
            )
            
            if ai_response:
                current_app.logger.info(f"✅ STEP 5 SUCCESS: AI generated response: '{ai_response[:100]}...'")
                current_app.logger.info(f"📥 STEP 6: Sending response back to WhatsApp using phone_number_id {phone_number_id}")
                
                # Step 6: Send response back to WhatsApp using the correct phone_number_id
                # Set WABA context for save_outgoing_message
                waba_context = waba_internal_id
                
                send_result = send_message(
                    from_number, 
                    ai_response, 
                    phone_number_id,
                    node_id=current_node_id,
                    flowchart_id=active_flowchart.id,
                    response_type='dynamic'
                )
                
                if send_result.get('success'):
                    current_app.logger.info(f"✅ STEP 6 SUCCESS: Message sent to WhatsApp successfully")
                    current_app.logger.info(f"📥 STEP 7: Logging user message to chat_logs")
                    
                    # Update the incoming message with flowchart metadata
                    try:
                        # Find the most recent incoming message from this user and update it
                        recent_message = ChatLog.query.filter_by(
                            from_number=from_number,
                            message=message_text,
                            role='user'
                        ).order_by(ChatLog.timestamp.desc()).first()
                        
                        if recent_message:
                            recent_message.node_id = current_node_id
                            recent_message.flowchart_id = active_flowchart.id
                            recent_message.response_type = 'user_input'
                            db.session.commit()
                            current_app.logger.info(f"📊 Updated user message with flowchart metadata")
                    except Exception as update_error:
                        current_app.logger.error(f"❌ Error updating user message metadata: {update_error}")
                        db.session.rollback()
                else:
                    current_app.logger.error(f"❌ Failed to send response: {send_result.get('error')}")
            else:
                current_app.logger.error("❌ AI response generation failed")
        else:
            current_app.logger.warning("⚠️ No prompt found for current node")
            
    except Exception as e:
        current_app.logger.error(f"❌ Process WhatsApp message error: {str(e)}")

def get_next_node_id(current_node_id, edges, user_message):
    """Determine next node based on current node and user response"""
    try:
        # Find edges from current node
        outgoing_edges = [edge for edge in edges if edge['source'] == current_node_id]
        
        if not outgoing_edges:
            # No outgoing edges, stay on current node
            return current_node_id
        
        # For now, take the first available edge (can be enhanced with condition matching)
        next_edge = outgoing_edges[0]
        return next_edge['target']
        
    except Exception as e:
        current_app.logger.error(f"❌ Error determining next node: {str(e)}")
        return current_node_id

def generate_smart_reply(user_input, node_prompt=None, node_id=None, flowchart_id=None):
    """Generate smart reply using OpenRouter API with strict node-based control"""
    try:
        
        current_app.logger.info(f"🤖 Generating smart reply for node {node_id}")
        current_app.logger.info(f"👤 User input: '{user_input}'")
        current_app.logger.info(f"📋 Node prompt preview: '{node_prompt[:100] if node_prompt else 'None'}...'")
        
        # Check for OpenRouter API key
        openrouter_api_key = os.environ.get('OPENROUTER_API_KEY')
        if not openrouter_api_key:
            current_app.logger.error("❌ OPENROUTER_API_KEY not configured")
            return None
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {openrouter_api_key}",
            "Content-Type": "application/json"
        }
        
        # Strict system prompt for node-based control
        system_prompt = """
        You are a WhatsApp chatbot assistant. Follow these STRICT rules:
        1. ONLY respond to the current node's specific instructions
        2. DO NOT jump ahead to completion or confirmation responses
        3. Stay focused on the current step only
        4. Keep responses concise and relevant
        5. Use a friendly, conversational tone
        """
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"CURRENT NODE: {node_prompt}\n\nUser: {user_input}"}
        ]
        
        data = {
            "model": "openai/gpt-4o-mini",
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1000
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]
            current_app.logger.info(f"✅ AI response generated: {ai_response[:100]}...")
            return ai_response
        else:
            current_app.logger.error(f"❌ OpenRouter API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        current_app.logger.error(f"❌ Smart reply generation error: {str(e)}")
        return None



def calculate_dashboard_metrics():
    """Calculate dashboard metrics"""
    try:
        from app.models import ChatLog
        from sqlalchemy import func
        
        # Get basic metrics
        total_conversations = ChatLog.query.distinct(ChatLog.from_number).count()
        total_messages = ChatLog.query.count()
        
        # For now, return sample metrics
        # In production, this would calculate real metrics from the database
        metrics = {
            'total_conversations': total_conversations or 47,
            'active_flows': 3,
            'success_rate': 94.2,
            'phone_numbers': 2,
            'new_users_engaged': 23,
            'avg_response_time': 1.8,
            'conversation_change': 12.5,
            'flows_change': 0.0,
            'success_rate_change': 2.1,
            'phone_change': 0.0,
            'new_users_change': 15.0,
            'response_time_change': -0.3,
            'chat_volume_data': {
                'dates': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                'messages': [45, 52, 38, 67, 43, 29, 35],
                'users': [12, 15, 11, 18, 13, 8, 10]
            }
        }
        
        return {'metrics': metrics}
        
    except Exception as e:
        current_app.logger.error(f"❌ Error calculating dashboard metrics: {str(e)}")
        metrics = {
            'total_conversations': 0,
            'active_flows': 0,
            'success_rate': 0.0,
            'phone_numbers': 0,
            'new_users_engaged': 0,
            'avg_response_time': 1.8,
            'conversation_change': 0.0,
            'flows_change': 0.0,
            'success_rate_change': 0.0,
            'phone_change': 0.0,
            'new_users_change': 0.0,
            'response_time_change': 0.0,
            'chat_volume_data': {
                'dates': ['Today'],
                'messages': [0],
                'users': [0]
            }
        }
        
        return {'metrics': metrics}

def process_template_status_update(status_data):
    """Process template status update webhook from Meta"""
    try:
        template_id = status_data.get('message_template_id')
        template_name = status_data.get('message_template_name')
        new_status = status_data.get('event')  # APPROVED, REJECTED, etc.
        reason = status_data.get('reason', '')
        
        current_app.logger.info(f"📋 Template status update: {template_name} (ID: {template_id}) → {new_status}")
        
        if not template_id or not template_name or not new_status:
            current_app.logger.warning("⚠️ Incomplete template status data received")
            return
        
        # Find template in database by template_id (Meta's ID)
        template = WhatsAppTemplate.query.filter_by(template_id=str(template_id)).first()
        
        if template:
            old_status = template.status
            template.status = new_status
            template.updated_at = datetime.utcnow()
            
            # Retry database commit with connection handling
            max_retries = 3
            for retry in range(max_retries):
                try:
                    db.session.commit()
                    current_app.logger.info(f"✅ Updated template {template_name}: {old_status} → {new_status}")
                    break
                except Exception as e:
                    current_app.logger.warning(f"⚠️ Database update attempt {retry + 1} failed: {str(e)}")
                    db.session.rollback()
                    if retry < max_retries - 1:
                        db.session.close()  # Reset connection
                    else:
                        current_app.logger.error(f"❌ Failed to update template status after {max_retries} attempts")
        else:
            current_app.logger.warning(f"⚠️ Template {template_name} (ID: {template_id}) not found in local database")
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error processing template status update: {str(e)}")