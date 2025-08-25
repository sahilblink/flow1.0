"""
WhatsApp Routes
Handles webhook endpoints, messaging, and WhatsApp Business API integration
"""
import json
import uuid
import requests
from flask import request, jsonify, current_app, render_template, session, flash, redirect, url_for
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

@bp.route('/templates')
def templates():
    """Templates management page"""
    try:
        from app.auth.services import login_required
        # For now, return basic template page
        return render_template('templates.html')
    except Exception as e:
        current_app.logger.error(f"❌ Templates page error: {str(e)}")
        return render_template('templates.html', error=str(e))

@bp.route('/broadcast')
def broadcast():
    """Broadcast management page"""
    try:
        from app.auth.services import login_required
        return render_template('broadcast.html')
    except Exception as e:
        current_app.logger.error(f"❌ Broadcast page error: {str(e)}")
        return render_template('broadcast.html', error=str(e))

@bp.route('/campaigns')
def campaigns():
    """Campaigns page"""
    try:
        from app.auth.services import login_required
        return render_template('campaigns.html')
    except Exception as e:
        current_app.logger.error(f"❌ Campaigns page error: {str(e)}")
        return render_template('campaigns.html', error=str(e))

@bp.route('/create-broadcast')
def create_broadcast():
    """Create new broadcast page"""
    try:
        from app.auth.services import login_required
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to create broadcasts', 'error')
            return redirect(url_for('auth.login'))

        # Get WABA options for user
        from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
        waba_options = get_waba_options_for_user(user_id)
        active_waba_id = get_active_waba_id()

        return render_template('create_broadcast.html',
                             waba_options=waba_options,
                             active_waba_id=active_waba_id,
                             user_id=user_id)
    except Exception as e:
        current_app.logger.error(f"❌ Error loading create broadcast page: {str(e)}")
        flash('Error loading create broadcast page', 'error')
        return redirect(url_for('whatsapp.broadcast'))

@bp.route('/create-template')
def create_template():
    """Create template page"""
    try:
        from app.auth.services import login_required
        return render_template('create_template.html')
    except Exception as e:
        current_app.logger.error(f"❌ Create template page error: {str(e)}")
        return render_template('create_template.html', error=str(e))

# API Endpoints

@bp.route('/api/templates', methods=['GET'])
def api_get_templates():
    """API endpoint to get WhatsApp message templates"""
    try:
        from app.auth.services import get_current_user
        
        # Get current user
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA ID
        from app.whatsapp.services import get_active_waba_id
        waba_id = get_active_waba_id()
        if not waba_id:
            return jsonify({
                'success': False,
                'error': 'No WhatsApp Business Account found'
            }), 400

        current_app.logger.info(f"📋 Fetching templates for user {user_id}, WABA {waba_id}")

        # For now, return sample templates
        # In production, this would query the database
        sample_templates = [
            {
                'id': 'welcome_message',
                'name': 'welcome_message',
                'display_name': 'Welcome Message (Marketing)',
                'category': 'marketing',
                'language': 'en',
                'status': 'APPROVED'
            },
            {
                'id': 'order_confirmation',
                'name': 'order_confirmation',
                'display_name': 'Order Confirmation (Transactional)',
                'category': 'transactional',
                'language': 'en',
                'status': 'APPROVED'
            }
        ]

        return jsonify({
            'success': True,
            'templates': sample_templates,
            'total': len(sample_templates)
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error in api_get_templates: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch templates'
        }), 500

@bp.route('/api/templates/refresh/<template_id>', methods=['POST'])
def api_refresh_template(template_id):
    """Refresh individual template status from Meta API"""
    try:
        # Get current user and validate
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get access token
        access_token = session.get('access_token')
        if not access_token:
            return jsonify({'error': 'No access token found. Please reconnect your account.'}), 401

        current_app.logger.info(f"🔄 Refreshing template {template_id}")

        # For now, return success
        # In production, this would call Meta API
        return jsonify({
            'success': True,
            'message': f'Template {template_id} status updated successfully',
            'template': {
                'id': template_id,
                'name': template_id,
                'status': 'APPROVED',
                'previous_status': 'PENDING'
            }
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing template {template_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Failed to refresh template: {str(e)}'
        }), 500

@bp.route('/api/broadcasts', methods=['GET'])
def api_get_broadcasts():
    """API endpoint to get broadcasts"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching broadcasts for user {user_id}")

        # For now, return sample broadcasts
        sample_broadcasts = [
            {
                'id': '1',
                'name': 'Welcome Campaign',
                'description': 'Welcome new customers',
                'status': 'active',
                'created': '2024-01-15',
                'flows': 1,
                'templates': ['welcome_message']
            },
            {
                'id': '2',
                'name': 'Order Updates',
                'description': 'Order confirmation messages',
                'status': 'active',
                'created': '2024-01-10',
                'flows': 1,
                'templates': ['order_confirmation']
            }
        ]

        return jsonify({
            'success': True,
            'broadcasts': sample_broadcasts,
            'total': len(sample_broadcasts)
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error in api_get_broadcasts: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch broadcasts'
        }), 500

@bp.route('/api/broadcasts', methods=['POST'])
def api_create_broadcast():
    """API endpoint to create a new broadcast"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        data = request.get_json()
        name = data.get('name', '')
        description = data.get('description', '')
        
        if not name:
            return jsonify({
                'success': False,
                'error': 'Broadcast name is required'
            }), 400

        current_app.logger.info(f"📺 Creating broadcast: {name}")

        # For now, return success
        # In production, this would create in database
        broadcast_id = str(uuid.uuid4())
        
        return jsonify({
            'success': True,
            'message': 'Broadcast created successfully',
            'broadcast': {
                'id': broadcast_id,
                'name': name,
                'description': description,
                'status': 'draft'
            }
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error creating broadcast: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to create broadcast'
        }), 500

@bp.route('/api/broadcasts/<broadcast_id>', methods=['DELETE'])
def api_delete_broadcast(broadcast_id):
    """API endpoint to delete a broadcast"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"🗑️ Deleting broadcast: {broadcast_id}")

        # For now, return success
        # In production, this would delete from database
        return jsonify({
            'success': True,
            'message': 'Broadcast deleted successfully'
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error deleting broadcast {broadcast_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to delete broadcast'
        }), 500

# Contact Management APIs

@bp.route('/api/contact-lists', methods=['GET'])
def api_contact_lists():
    """API endpoint to get contact lists"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching contact lists for user {user_id}")

        # For now, return sample contact lists
        # In production, this would query the database
        sample_contact_lists = [
            {
                'id': '1',
                'name': 'Customer List A',
                'created_at': '2024-01-15T10:00:00Z',
                'contact_count': 150
            },
            {
                'id': '2',
                'name': 'Newsletter Subscribers',
                'created_at': '2024-01-10T15:30:00Z',
                'contact_count': 250
            }
        ]

        return jsonify({
            'success': True,
            'contact_lists': sample_contact_lists
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error fetching contact lists: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch contact lists',
            'contact_lists': []
        }), 500

@bp.route('/api/contact-lists/upload', methods=['POST'])
def api_upload_contacts():
    """API endpoint to upload contact list from Excel file"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get form data
        list_name = request.form.get('list_name', '').strip()

        if not list_name:
            return jsonify({
                'success': False,
                'error': 'Contact list name is required'
            }), 400

        # Check if file is uploaded
        if 'excel_file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No Excel file uploaded'
            }), 400

        file = request.files['excel_file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400

        # Validate file type
        if not file.filename.lower().endswith(('.xlsx', '.xls')):
            return jsonify({
                'success': False,
                'error': 'Invalid file type. Please upload .xlsx or .xls files only'
            }), 400

        current_app.logger.info(f"📄 Processing contact upload: {list_name} from {file.filename}")

        # For now, return success without actually processing
        # In production, this would use pandas to read Excel and save to database
        return jsonify({
            'success': True,
            'message': f'Contact list "{list_name}" uploaded successfully',
            'contact_list': {
                'id': str(uuid.uuid4()),
                'name': list_name,
                'contacts_added': 100,  # Mock count
                'created_at': '2024-01-15T10:00:00Z'
            }
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error uploading contacts: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Error uploading contacts: {str(e)}'
        }), 500

@bp.route('/api/broadcast/templates', methods=['GET'])
def api_broadcast_templates():
    """API endpoint to get WhatsApp templates for broadcast"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching broadcast templates for user {user_id}")

        # For now, return sample templates
        # In production, this would query the database
        sample_templates = [
            {
                'id': 'welcome_message',
                'name': 'welcome_message',
                'display_name': 'Welcome Message (Marketing)',
                'category': 'marketing',
                'language': 'en',
                'components': []
            },
            {
                'id': 'order_confirmation',
                'name': 'order_confirmation',
                'display_name': 'Order Confirmation (Transactional)',
                'category': 'transactional',
                'language': 'en',
                'components': []
            }
        ]

        return jsonify({
            'success': True,
            'templates': sample_templates
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error in api_broadcast_templates: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'templates': []
        }), 500

# Additional route endpoints

@bp.route('/contact-lists')
def contact_lists():
    """Contact lists page"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to view contact lists', 'error')
            return redirect(url_for('auth.login'))

        return render_template('contact_lists.html')
    except Exception as e:
        current_app.logger.error(f"❌ Contact lists page error: {str(e)}")
        return render_template('contact_lists.html', error=str(e))

@bp.route('/quick-launch')
def quick_launch():
    """Quick Launch broadcast page"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to use Quick Launch', 'error')
            return redirect(url_for('auth.login'))

        # Get WABA options for user
        from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
        waba_options = get_waba_options_for_user(user_id)
        active_waba_id = get_active_waba_id()

        return render_template('quick_launch.html',
                             waba_options=waba_options,
                             active_waba_id=active_waba_id,
                             user_id=user_id)
    except Exception as e:
        current_app.logger.error(f"❌ Error loading quick launch page: {str(e)}")
        flash('Error loading quick launch page', 'error')
        return redirect(url_for('whatsapp.broadcast'))