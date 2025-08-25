"""
WhatsApp Routes
Handles webhook endpoints, messaging, and WhatsApp Business API integration
"""
import json
import requests
from flask import request, jsonify, current_app, render_template
from app.whatsapp import bp
from app.whatsapp.models import ChatLog
from app.whatsapp.services import process_webhook, send_message, verify_webhook
from app.extensions import db

@bp.route('/webhook', methods=['GET', 'POST'])
def webhook():
    """WhatsApp webhook endpoint"""
    if request.method == 'GET':
        return verify_webhook(request)
    elif request.method == 'POST':
        return process_webhook(request)

@bp.route('/send-message', methods=['POST'])
def send_whatsapp_message():
    """Send WhatsApp message via API"""
    try:
        data = request.get_json()
        phone_number = data.get('phone_number')
        message = data.get('message')
        
        if not phone_number or not message:
            return jsonify({'error': 'Phone number and message are required'}), 400
        
        result = send_message(phone_number, message)
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"❌ Send message error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/chat-history')
def chat_history():
    """Display chat history"""
    try:
        # Get chat logs with pagination
        page = request.args.get('page', 1, type=int)
        per_page = 50
        
        chat_logs = ChatLog.query.order_by(ChatLog.timestamp.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return render_template('chat_history.html', chat_logs=chat_logs)
        
    except Exception as e:
        current_app.logger.error(f"❌ Chat history error: {str(e)}")
        return render_template('chat_history.html', chat_logs=None, error=str(e))

@bp.route('/chat-conversation/<phone_number>')
def chat_conversation(phone_number):
    """Display conversation with specific phone number"""
    try:
        # Get conversation history
        messages = ChatLog.query.filter(
            (ChatLog.from_number == phone_number) | (ChatLog.to_number == phone_number)
        ).order_by(ChatLog.timestamp.asc()).all()
        
        return render_template('chat_conversation.html', 
                             phone_number=phone_number, 
                             messages=messages)
        
    except Exception as e:
        current_app.logger.error(f"❌ Chat conversation error: {str(e)}")
        return render_template('chat_conversation.html', 
                             phone_number=phone_number, 
                             messages=[], 
                             error=str(e))

@bp.route('/manage-phones')
def manage_phones():
    """Manage phone numbers"""
    return render_template('manage_phones.html')