"""
WhatsApp Services
Business logic for WhatsApp Business API integration
"""
import json
import requests
from datetime import datetime
from flask import current_app, session
from app.extensions import db
from app.whatsapp.models import ChatLog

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
        from flask import jsonify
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
                    process_message_change(change['value'])
                    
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

def save_incoming_message(message, message_data):
    """Save incoming message to database"""
    try:
        from_number = message.get('from', '')
        message_text = message.get('text', {}).get('body', '')
        message_type = message.get('type', 'text')
        webhook_id = message.get('id', '')
        
        # Get WABA ID from metadata
        waba_id = message_data.get('metadata', {}).get('display_phone_number_id', '')
        
        # Create chat log entry
        chat_log = ChatLog(
            from_number=from_number,
            to_number=waba_id,  # Using WABA ID as to_number for now
            message=message_text,
            message_type=message_type,
            role='user',
            waba_id=waba_id,
            webhook_id=webhook_id,
            timestamp=datetime.utcnow()
        )
        
        db.session.add(chat_log)
        db.session.commit()
        
        current_app.logger.info(f"💬 Saved message: {from_number} -> {message_text[:50]}")
        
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

def send_message(phone_number, message_text):
    """Send WhatsApp message"""
    try:
        access_token = current_app.config.get('META_ACCESS_TOKEN')
        phone_number_id = current_app.config.get('PHONE_NUMBER_ID')
        
        if not access_token or access_token == 'YOUR_FRESH_TOKEN_HERE':
            return {'success': False, 'error': 'Access token not configured'}
        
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
        
        response = requests.post(url, json=payload, headers=headers)
        result = response.json()
        
        if response.status_code == 200:
            # Save outgoing message
            save_outgoing_message(phone_number, message_text, result)
            current_app.logger.info(f"✅ Message sent to {phone_number}")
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

def get_active_waba_id():
    """Get the active WABA ID with session-first approach"""
    try:
        from flask import session
        # Get current user_id from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            current_app.logger.warning("No user logged in")
            return None

        # Keep user_id as string - no UUID object conversion
        if not isinstance(current_user_id, str):
            current_user_id = str(current_user_id)

        # First priority: Check session for user-selected WABA
        if 'waba_id' in session and session['waba_id']:
            selected_waba = session['waba_id']
            current_app.logger.info(f"Using session WABA: {selected_waba}")
            return selected_waba

        # Second priority: Get default WABA from user's Business Manager accounts
        from app.whatsapp.models import WhatsAppBusinessAccount, BusinessManagerAccount
        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                BusinessManagerAccount.user_id == current_user_id
            ).first()

        if waba:
            current_app.logger.info(f"Using default WABA: {waba.waba_id}")
            return waba.waba_id

        current_app.logger.warning(f"No WABA found for user {current_user_id}")
        return None

    except Exception as e:
        current_app.logger.error(f"❌ Error getting active WABA ID: {str(e)}")
        return None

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
        from app.whatsapp.models import WhatsAppBusinessAccount, BusinessManagerAccount
        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                WhatsAppBusinessAccount.waba_id == waba_id,
                BusinessManagerAccount.user_id == current_user_id
            ).first()

        return waba is not None

    except Exception as e:
        current_app.logger.error(f"❌ Error validating WABA access: {str(e)}")
        return False

def get_waba_options_for_user(user_id):
    """Get WABA options for dropdown selection"""
    try:
        from app.whatsapp.models import WhatsAppBusinessAccount, BusinessManagerAccount
        
        wabas = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                BusinessManagerAccount.user_id == user_id
            ).all()
        
        options = []
        for waba in wabas:
            options.append({
                'waba_id': waba.waba_id,
                'name': waba.name,
                'business_name': waba.business_name
            })
        
        return options
    except Exception as e:
        current_app.logger.error(f"❌ Error getting WABA options: {str(e)}")
        return []

def save_outgoing_message(phone_number, message_text, api_result):
    """Save outgoing message to database"""
    try:
        waba_id = current_app.config.get('WABA_ID')
        message_id = api_result.get('messages', [{}])[0].get('id', '')
        
        chat_log = ChatLog(
            from_number=waba_id,
            to_number=phone_number,
            message=message_text,
            message_type='text',
            role='bot',
            waba_id=waba_id,
            webhook_id=message_id,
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
        from app.whatsapp.models import WhatsAppBusinessAccount, PhoneNumber
        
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
        from app.whatsapp.models import BusinessAccount
        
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

def calculate_dashboard_metrics():
    """Calculate dashboard metrics"""
    try:
        from app.whatsapp.models import ChatLog
        from sqlalchemy import func
        
        # Get basic metrics
        total_conversations = ChatLog.query.distinct(ChatLog.from_number).count()
        total_messages = ChatLog.query.count()
        
        # For now, return sample metrics
        # In production, this would calculate real metrics from the database
        return {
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
    except Exception as e:
        current_app.logger.error(f"❌ Error calculating dashboard metrics: {str(e)}")
        return {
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