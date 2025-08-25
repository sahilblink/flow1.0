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
    """Get WABA options for user (placeholder)"""
    # This would typically query WhatsAppBusinessAccount model
    return []

def get_active_waba_id():
    """Get active WABA ID"""
    return current_app.config.get('WABA_ID')