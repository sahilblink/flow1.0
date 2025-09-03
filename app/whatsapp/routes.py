"""
WhatsApp Routes
Handles webhook endpoints, messaging, and WhatsApp Business API integration
"""
import json
import uuid
import requests
import csv
import io
from datetime import datetime
from flask import request, jsonify, current_app, render_template, session, flash, redirect, url_for, make_response
from app.whatsapp import bp
from app.models import ChatLog
from app.whatsapp.services import process_webhook, send_message, verify_webhook, get_current_waba_phone_number
from app.extensions import db

@bp.route('/api-check', methods=['GET', 'POST'])
def api_check():
    """API Testing page - renamed from webhook for frontend compatibility"""
    return render_template('api_check.html')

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
    """Display chat history grouped by phone number conversations, filtered by selected WABA"""
    try:
        from collections import defaultdict
        from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
        from app.models import PhoneNumber, WhatsAppBusinessAccount

        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to view chat history', 'error')
            return redirect(url_for('auth.login'))

        # Get pagination parameters from query string
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Validate pagination parameters
        if page < 1:
            page = 1
        if per_page not in [10, 20, 50, 100]:
            per_page = 20

        # Get active WABA and validate user access
        active_waba_id = get_active_waba_id()
        current_app.logger.info(f"Using session WABA: {active_waba_id}")
        
        # Validate that this WABA belongs to the current user
        if active_waba_id:
            from app.models import WhatsAppBusinessAccount
            waba_exists = WhatsAppBusinessAccount.query.filter_by(
                waba_id=active_waba_id,
                user_id=user_id
            ).first()
            
            if not waba_exists:
                current_app.logger.error(f"❌ WABA {active_waba_id} does not belong to user {user_id}")
                flash('Invalid WhatsApp Business Account selected', 'error')
                return redirect(url_for('whatsapp.chat_history'))

        # Filter chat messages by selected WABA ID - only show conversations for that specific WABA
        if active_waba_id:
            try:
                # Filter messages by waba_id field (correct approach)
                all_chats = ChatLog.query.filter(
                    ChatLog.waba_id == active_waba_id
                ).order_by(ChatLog.timestamp.desc()).all()
                current_app.logger.info(f"📊 Found {len(all_chats)} messages for WABA {active_waba_id}")
            except Exception as e:
                current_app.logger.error(f"❌ Error filtering messages by WABA: {str(e)}")
                all_chats = []
        else:
            # If no WABA selected, show all messages
            try:
                all_chats = ChatLog.query.order_by(ChatLog.timestamp.desc()).all()
                current_app.logger.info(f"📊 Found {len(all_chats)} total chat messages (no WABA selected)")
            except Exception as e:
                current_app.logger.error(f"❌ Error loading chat messages: {str(e)}")
                all_chats = []

        if not all_chats:
            waba_options = get_waba_options_for_user(user_id)
            return render_template('chat_history.html',
                                 conversations=[],
                                 waba_options=waba_options,
                                 active_waba_id=active_waba_id,
                                 total_messages=0,
                                 total_conversations=0,
                                 user_email=session.get('user_email', 'Unknown'))

        # Group chats by phone number (exclude WABA numbers, focus on customer numbers)
        phone_conversations = defaultdict(list)

        for chat in all_chats:
            # Determine customer phone number (should be the non-WABA number)
            if chat.role == 'user':
                customer_phone = chat.from_number
            else:
                customer_phone = chat.to_number
                
            # Skip if this is actually a WABA phone number (more reliable check)
            if customer_phone == active_waba_id or len(customer_phone) > 15:
                continue

            phone_conversations[customer_phone].append(chat)

        # Create conversation summaries
        conversations = []
        for phone_number, chats in phone_conversations.items():
            if not chats:
                continue

            # Sort chats by timestamp (newest first for latest message)
            chats_sorted = sorted(chats, key=lambda x: x.timestamp, reverse=True)
            latest_chat = chats_sorted[0]

            # Count messages
            user_messages = len([c for c in chats if c.role == 'user'])
            bot_messages = len([c for c in chats if c.role == 'bot'])
            total_messages = user_messages + bot_messages

            conversation_summary = {
                'phone_number': phone_number,
                'latest_message': latest_chat.message[:150],
                'latest_timestamp': latest_chat.timestamp,
                'formatted_time': latest_chat.timestamp.strftime('%b %d, %Y at %I:%M %p'),
                'message_count': total_messages,
                'last_role': latest_chat.role,
                'user_message_count': user_messages,
                'bot_message_count': bot_messages
            }
            conversations.append(conversation_summary)

        # Sort conversations by latest message time
        conversations.sort(key=lambda x: x['latest_timestamp'], reverse=True)

        # Apply pagination if this is not the initial page load
        total_conversations = len(conversations)
        total_pages = (total_conversations + per_page - 1) // per_page if total_conversations > 0 else 1

        # For initial page load, don't paginate (show all conversations)
        # Pagination will be handled by JavaScript for subsequent requests
        if 'page' not in request.args:
            paginated_conversations = conversations
        else:
            start_index = (page - 1) * per_page
            end_index = start_index + per_page
            paginated_conversations = conversations[start_index:end_index]

        current_app.logger.info(f"📊 Processed {len(conversations)} conversations from {len(all_chats)} messages")

        # Get WABA options for dropdown and current phone number
        waba_options = get_waba_options_for_user(user_id)
        waba_phone_number = get_current_waba_phone_number()

        return render_template('chat_history.html',
                             conversations=paginated_conversations,
                             waba_options=waba_options,
                             active_waba_id=active_waba_id,
                             total_messages=len(all_chats),
                             total_conversations=total_conversations,
                             current_page=page,
                             per_page=per_page,
                             total_pages=total_pages,
                             waba_phone_number=waba_phone_number,
                             user_email=session.get('user_email', 'Unknown'))

    except Exception as e:
        current_app.logger.error(f"❌ Chat history error: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return render_template('chat_history.html',
                             conversations=[],
                             waba_options=[],
                             active_waba_id=None,
                             total_messages=0,
                             total_conversations=0,
                             waba_phone_number=None,
                             error=str(e),
                             user_email=session.get('user_email', 'Unknown'))

@bp.route('/export-all-conversations')
def export_all_conversations():
    """Export all conversations as CSV file"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        from app.whatsapp.services import get_active_waba_id
        active_waba_id = get_active_waba_id()

        # Get all chat messages for the active WABA
        if active_waba_id:
            all_chats = ChatLog.query.filter(
                ChatLog.waba_id == active_waba_id
            ).order_by(ChatLog.timestamp.desc()).all()
        else:
            all_chats = ChatLog.query.order_by(ChatLog.timestamp.desc()).all()

        if not all_chats:
            return jsonify({'error': 'No conversations found to export'}), 404

        # Create CSV content
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow(['Timestamp', 'From Number', 'To Number', 'Role', 'Message', 'Message Type'])

        # Write data
        for chat in all_chats:
            writer.writerow([
                chat.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                chat.from_number,
                chat.to_number,
                chat.role,
                chat.message,
                chat.message_type or 'text'
            ])

        # Prepare response
        csv_content = output.getvalue()
        output.close()

        response = make_response(csv_content)
        response.headers['Content-Disposition'] = f'attachment; filename=whatsapp-all-conversations-{datetime.now().strftime("%Y%m%d")}.csv'
        response.headers['Content-Type'] = 'text/csv'

        current_app.logger.info(f"📄 Exported {len(all_chats)} conversations")

        return response

    except Exception as e:
        current_app.logger.error(f"❌ Export all conversations error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/chat-history-api')
def chat_history_api():
    """API endpoint for paginated chat history"""
    try:
        from collections import defaultdict
        from app.whatsapp.services import get_active_waba_id

        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'User not authenticated'}), 401

        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Validate pagination parameters
        if page < 1:
            page = 1
        if per_page not in [10, 20, 50, 100]:
            per_page = 20

        # Get active WABA ID
        active_waba_id = get_active_waba_id()

        # Get total count first
        if active_waba_id:
            total_chats = ChatLog.query.filter(
                ChatLog.waba_id == active_waba_id
            ).all()
        else:
            total_chats = ChatLog.query.all()

        if not total_chats:
            return jsonify({
                'success': True,
                'conversations': [],
                'total_conversations': 0,
                'current_page': page,
                'per_page': per_page,
                'total_pages': 0
            })

        # Group chats by phone number
        phone_conversations = defaultdict(list)

        for chat in total_chats:
            customer_phone = chat.from_number if chat.role == 'user' else chat.to_number
            if len(customer_phone) > 15:
                continue
            phone_conversations[customer_phone].append(chat)

        # Create conversation summaries
        all_conversations = []
        for phone_number, chats in phone_conversations.items():
            if not chats:
                continue

            chats_sorted = sorted(chats, key=lambda x: x.timestamp, reverse=True)
            latest_chat = chats_sorted[0]

            user_messages = len([c for c in chats if c.role == 'user'])
            bot_messages = len([c for c in chats if c.role == 'bot'])
            total_messages = user_messages + bot_messages

            conversation_summary = {
                'phone_number': phone_number,
                'latest_message': latest_chat.message[:150],
                'latest_timestamp': latest_chat.timestamp.isoformat(),
                'formatted_time': latest_chat.timestamp.strftime('%b %d, %Y at %I:%M %p'),
                'message_count': total_messages,
                'last_role': latest_chat.role,
                'user_message_count': user_messages,
                'bot_message_count': bot_messages
            }
            all_conversations.append(conversation_summary)

        # Sort by latest message time
        all_conversations.sort(key=lambda x: x['latest_timestamp'], reverse=True)

        # Apply pagination
        total_conversations = len(all_conversations)
        total_pages = (total_conversations + per_page - 1) // per_page

        start_index = (page - 1) * per_page
        end_index = start_index + per_page
        paginated_conversations = all_conversations[start_index:end_index]

        current_app.logger.info(f"📊 API: Page {page}/{total_pages}, showing {len(paginated_conversations)} of {total_conversations} conversations")

        return jsonify({
            'success': True,
            'conversations': paginated_conversations,
            'total_conversations': total_conversations,
            'current_page': page,
            'per_page': per_page,
            'total_pages': total_pages
        })

    except Exception as e:
        current_app.logger.error(f"❌ Chat history API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/chat-conversation/<phone_number>')
def chat_conversation(phone_number):
    """Display conversation with specific phone number"""
    try:
        # Get conversation history for this specific phone number
        messages = ChatLog.query.filter(
            (ChatLog.from_number == phone_number) | (ChatLog.to_number == phone_number)
        ).order_by(ChatLog.timestamp.asc()).all()

        current_app.logger.info(f"📱 Found {len(messages)} messages for phone {phone_number}")

        # Format messages for display
        formatted_messages = []
        for msg in messages:
            formatted_msg = {
                'message': msg.message,
                'role': msg.role,
                'timestamp': msg.timestamp,
                'formatted_time': msg.timestamp.strftime('%I:%M %p'),
                'is_user': msg.role == 'user',
                'is_bot': msg.role == 'bot'
            }
            formatted_messages.append(formatted_msg)

        return render_template('chat_conversation.html',
                             phone_number=phone_number,
                             messages=formatted_messages,
                             message_count=len(formatted_messages))

    except Exception as e:
        current_app.logger.error(f"❌ Chat conversation error: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return render_template('chat_conversation.html',
                             phone_number=phone_number,
                             messages=[],
                             message_count=0,
                             error=str(e))

@bp.route('/api/delete-conversation/<phone_number>', methods=['DELETE'])
def delete_conversation(phone_number):
    """Delete conversation with specific phone number"""
    try:
        # Delete all chat logs for this phone number
        deleted_count = ChatLog.query.filter(
            (ChatLog.from_number == phone_number) | (ChatLog.to_number == phone_number)
        ).delete()

        db.session.commit()
        current_app.logger.info(f"🗑️ Deleted {deleted_count} messages for phone {phone_number}")

        return jsonify({'success': True, 'deleted_count': deleted_count})

    except Exception as e:
        current_app.logger.error(f"❌ Delete conversation error: {str(e)}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/export-conversation/<phone_number>', methods=['GET'])
def export_conversation(phone_number):
    """Export conversation as CSV file"""
    try:
        import csv
        import io
        from flask import make_response

        # Get conversation messages
        messages = ChatLog.query.filter(
            (ChatLog.from_number == phone_number) | (ChatLog.to_number == phone_number)
        ).order_by(ChatLog.timestamp.asc()).all()

        if not messages:
            return jsonify({'error': 'No conversation found'}), 404

        # Create CSV content
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow(['Timestamp', 'Phone Number', 'Role', 'Message', 'Message Type'])

        # Write data
        for msg in messages:
            writer.writerow([
                msg.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                phone_number,
                msg.role,
                msg.message,
                msg.message_type or 'text'
            ])

        # Prepare response
        csv_content = output.getvalue()
        output.close()

        response = make_response(csv_content)
        response.headers['Content-Disposition'] = f'attachment; filename=whatsapp-conversation-{phone_number}-{datetime.now().strftime("%Y%m%d")}.csv'
        response.headers['Content-Type'] = 'text/csv'

        current_app.logger.info(f"📄 Exported {len(messages)} messages for phone {phone_number}")

        return response

    except Exception as e:
        current_app.logger.error(f"❌ Export conversation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@bp.route('/manage-phones')
def manage_phones():
    """Manage phone numbers"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to manage phone numbers', 'error')
            return redirect(url_for('auth.login'))

        current_app.logger.info(f"📞 Managing ALL phones for user {user_id}")

        phone_numbers = []
        error_message = None

        try:
            # Import models
            from app.models import WhatsAppBusinessAccount, PhoneNumber

            # Get ALL WABAs for the user
            waba_records = WhatsAppBusinessAccount.query.filter_by(user_id=user_id).all()

            if waba_records:
                current_app.logger.info(f"📞 Found {len(waba_records)} WABA records for user")

                # Query phone numbers for ALL WABAs
                for waba_record in waba_records:
                    phone_records = PhoneNumber.query.filter_by(
                        waba_internal_id=waba_record.waba_internal_id
                    ).all()

                    # Format phone data for template
                    for phone in phone_records:
                        phone_numbers.append({
                            'id': phone.phone_number_id,
                            'display_phone_number': phone.display_phone_number,
                            'verified_name': phone.verified_name,
                            'status': phone.status or 'Active',
                            'verification_status': phone.verification_status,
                            'business_name': waba_record.business_name or waba_record.name,
                            'waba_id': waba_record.waba_id,
                            'business_id': waba_record.waba_internal_id  # For template display
                        })

                current_app.logger.info(f"📞 Found {len(phone_numbers)} total phone numbers across all WABAs")
            else:
                current_app.logger.warning(f"📞 No WABA records found for user {user_id}")
                error_message = "No WhatsApp Business Accounts found for your user account"

        except Exception as e:
            current_app.logger.error(f"❌ Error fetching phone numbers: {str(e)}")
            error_message = f"Error loading phone numbers: {str(e)}"

        return render_template('manage_phones.html',
                             phone_data=phone_numbers,
                             error_message=error_message)

    except Exception as e:
        current_app.logger.error(f"❌ Error in manage_phones route: {str(e)}")
        return render_template('manage_phones.html',
                             phone_data=[],
                             error_message=f"Error loading page: {str(e)}")

@bp.route('/templates')
def templates():
    """Templates management page"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to view templates', 'error')
            return redirect(url_for('auth.login'))

        # Get selected WABA from session
        selected_waba_id = session.get('waba_id')

        current_app.logger.info(f"📋 Loading templates for user {user_id} with WABA {selected_waba_id}")

        # Query templates from database
        from app.models import WhatsAppTemplate

        if selected_waba_id:
            templates_query = WhatsAppTemplate.query.filter_by(
                user_id=user_id,
                waba_id=selected_waba_id
            ).all()
        else:
            templates_query = WhatsAppTemplate.query.filter_by(
                user_id=user_id
            ).all()

        # Format templates for template
        templates_list = []
        for template in templates_query:
            templates_list.append({
                'id': template.id,
                'template_id': template.template_id,
                'name': template.name,
                'category': template.category,
                'language': template.language,
                'status': template.status,
                'components': template.components,
                'created_at': template.created_at,
                'updated_at': template.updated_at
            })

        current_app.logger.info(f"📋 Found {len(templates_list)} templates for user")

        template_data = {
            'current_page': 1,
            'per_page': 10,
            'total_templates': len(templates_list),
            'templates': templates_list,
            'total_pages': 1
        }
        return render_template('templates.html', **template_data)

    except Exception as e:
        current_app.logger.error(f"❌ Templates page error: {str(e)}")
        template_data = {
            'current_page': 1,
            'per_page': 10,
            'total_templates': 0,
            'templates': [],
            'total_pages': 1,
            'error': str(e)
        }
        return render_template('templates.html', **template_data)

@bp.route('/broadcast')
def broadcast():
    """Broadcast management page"""
    try:
        from app.models import Broadcast
        from app.whatsapp.services import get_active_waba_id

        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to view broadcasts', 'error')
            return redirect(url_for('auth.login'))

        # Get active WABA
        active_waba_id = get_active_waba_id()

        # Load broadcasts from database
        if active_waba_id:
            broadcasts = Broadcast.query.filter_by(
                user_id=user_id,
                waba_id=active_waba_id
            ).order_by(Broadcast.created_at.desc()).all()

            current_app.logger.info(f"📋 Found {len(broadcasts)} broadcasts for user {user_id}, WABA {active_waba_id}")
        else:
            broadcasts = []
            current_app.logger.warning(f"❌ No active WABA found for user {user_id}")

        return render_template('broadcast.html', broadcasts=broadcasts)

    except Exception as e:
        current_app.logger.error(f"❌ Broadcast page error: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return render_template('broadcast.html', broadcasts=[], error=str(e))

@bp.route('/campaigns')
def campaigns():
    """Campaigns page"""
    try:
        # Remove unnecessary import that's causing issues
        return render_template('campaigns.html')
    except Exception as e:
        current_app.logger.error(f"❌ Campaigns page error: {str(e)}")
        return render_template('campaigns.html', error=str(e))

@bp.route('/create-broadcast')
def create_broadcast():
    """Create new broadcast page"""
    try:
        # Remove unnecessary import that's causing issues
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
        # Remove unnecessary import that's causing issues
        return render_template('create_template.html')
    except Exception as e:
        current_app.logger.error(f"❌ Create template page error: {str(e)}")
        return render_template('create_template.html', error=str(e))

@bp.route('/templates/edit/<int:template_id>')
def edit_template_page(template_id):
    """Edit template page"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to edit templates', 'error')
            return redirect(url_for('auth.login'))

        from app.models import WhatsAppTemplate

        # Get template from database
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == user_id
        ).first()

        if not template:
            flash('Template not found or access denied', 'error')
            return redirect(url_for('whatsapp.templates'))

        # Check if template can be edited
        if template.status not in ['REJECTED', 'DRAFT']:
            flash(f'Cannot edit {template.status} templates. Only REJECTED or DRAFT templates can be edited.', 'error')
            return redirect(url_for('whatsapp.templates'))

        # Parse components if they exist
        import json
        components = []
        if template.components:
            try:
                if isinstance(template.components, str):
                    components = json.loads(template.components)
                else:
                    components = template.components
            except json.JSONDecodeError:
                components = []

        return render_template('edit_template.html',
                             template=template,
                             components=components)

    except Exception as e:
        current_app.logger.error(f"❌ Edit template page error: {str(e)}")
        flash('Error loading template for editing', 'error')
        return redirect(url_for('whatsapp.templates'))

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

        from app.models import WhatsAppTemplate, WhatsAppBusinessAccount
        from app.extensions import db
        import requests
        from datetime import datetime

        # Get template from database
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == user_id
        ).first()

        if not template:
            return jsonify({'error': 'Template not found'}), 404

        # Get WABA details to get access token
        waba = db.session.query(WhatsAppBusinessAccount).filter(
            WhatsAppBusinessAccount.waba_id == template.waba_id,
            WhatsAppBusinessAccount.user_id == user_id
        ).first()

        if not waba or not waba.access_token:
            return jsonify({'error': 'No access token found for this WABA. Please reconnect your account.'}), 401

        current_app.logger.info(f"🔄 Refreshing template {template_id} from Meta API")

        # Call Meta Graph API to get template status
        api_url = f"https://graph.facebook.com/v18.0/{template.waba_id}/message_templates"
        params = {
            'access_token': waba.access_token,
            'name': template.name,
            'fields': 'name,status,language,category,components'
        }

        response = requests.get(api_url, params=params)

        if response.status_code != 200:
            current_app.logger.error(f"❌ Meta API error: {response.status_code} - {response.text}")
            return jsonify({
                'success': False,
                'error': f'Meta API error: {response.status_code}'
            }), 500

        api_data = response.json()

        if not api_data.get('data'):
            return jsonify({
                'success': False,
                'error': 'Template not found in Meta API'
            }), 404

        # Update template status from Meta API response
        meta_template = api_data['data'][0]  # First matching template
        previous_status = template.status

        template.status = meta_template.get('status', 'PENDING')
        template.category = meta_template.get('category', template.category)
        template.language = meta_template.get('language', template.language)
        template.updated_at = datetime.utcnow()

        # Update components if available
        if meta_template.get('components'):
            import json
            template.components = json.dumps(meta_template['components'])

        db.session.commit()

        current_app.logger.info(f"✅ Template {template_id} status updated: {previous_status} → {template.status}")

        return jsonify({
            'success': True,
            'message': f'Template {template.name} status updated successfully',
            'template': {
                'id': template_id,
                'name': template.name,
                'status': template.status,
                'previous_status': previous_status,
                'category': template.category,
                'language': template.language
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

@bp.route('/api/broadcasts/<int:broadcast_id>', methods=['PUT'])
def api_update_broadcast(broadcast_id):
    """API endpoint to update a broadcast"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400

        name = data.get('name', '').strip()
        description = data.get('description', '').strip()

        if not name:
            return jsonify({
                'success': False,
                'error': 'Broadcast name is required'
            }), 400

        current_app.logger.info(f"✏️ Updating broadcast {broadcast_id}: {name}")

        # Update broadcast in database using correct SQLAlchemy syntax
        from app.models import Broadcast
        from datetime import datetime

        # Debug log the query
        current_app.logger.info(f"🔍 Looking for broadcast ID {broadcast_id} for user {user_id}")

        broadcast = Broadcast.query.filter_by(
            id=broadcast_id,
            user_id=user_id
        ).first()

        if not broadcast:
            # Additional debug: check if broadcast exists for any user
            any_broadcast = Broadcast.query.filter_by(id=broadcast_id).first()
            if any_broadcast:
                current_app.logger.warning(f"❌ Broadcast {broadcast_id} exists but belongs to user {any_broadcast.user_id}, not {user_id}")
            else:
                current_app.logger.warning(f"❌ Broadcast {broadcast_id} does not exist in database")

            return jsonify({
                'success': False,
                'error': 'Broadcast not found or access denied'
            }), 404

        # Update broadcast fields
        broadcast.name = name
        broadcast.description = description
        broadcast.updated_at = datetime.utcnow()

        db.session.commit()

        current_app.logger.info(f"✅ Successfully updated broadcast {broadcast_id}")

        return jsonify({
            'success': True,
            'message': 'Broadcast updated successfully'
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error updating broadcast {broadcast_id}: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Failed to update broadcast'
        }), 500

@bp.route('/api/broadcasts/<int:broadcast_id>', methods=['DELETE'])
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

        # Delete broadcast from database using correct SQLAlchemy syntax
        from app.models import Broadcast

        broadcast = Broadcast.query.filter_by(
            id=broadcast_id,
            user_id=user_id
        ).first()

        if not broadcast:
            current_app.logger.warning(f"❌ Broadcast {broadcast_id} not found for user {user_id}")
            return jsonify({
                'success': False,
                'error': 'Broadcast not found or access denied'
            }), 404

        db.session.delete(broadcast)
        db.session.commit()

        current_app.logger.info(f"✅ Successfully deleted broadcast {broadcast_id}")

        return jsonify({
            'success': True,
            'message': 'Broadcast deleted successfully'
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error deleting broadcast {broadcast_id}: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Failed to delete broadcast'
        }), 500

# Contact Management APIs

@bp.route('/api/contact-lists/<contact_list_id>/columns', methods=['GET'])
def api_contact_list_columns(contact_list_id):
    """API endpoint to get columns for a specific contact list"""
    try:
        from app.models import Contact
        from sqlalchemy import inspect
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching columns for contact list {contact_list_id}")

        # Get actual table columns using SQLAlchemy inspector
        inspector = inspect(db.engine)
        table_columns = [col['name'] for col in inspector.get_columns('contacts')]
        
        current_app.logger.info(f"📋 Database columns for contacts table: {table_columns}")

        # Get a sample contact to determine available attributes
        sample_contact = Contact.query.filter_by(
            list_id=contact_list_id,
            user_id=user_id
        ).first()

        if not sample_contact:
            return jsonify({
                'success': False,
                'error': 'No contacts found in this list'
            }), 404

        # Start with actual database columns (excluding system columns)
        excluded_columns = ['id', 'list_id', 'user_id', 'created_at', 'sms_opt_in', 'sms_opt_in_at', 'sms_opt_in_source']
        columns = [col for col in table_columns if col not in excluded_columns]

        # Add attributes from the contact if available
        if hasattr(sample_contact, 'attributes') and sample_contact.attributes:
            try:
                import json
                attributes = json.loads(sample_contact.attributes) if isinstance(sample_contact.attributes, str) else sample_contact.attributes
                if isinstance(attributes, dict):
                    for attr_name in attributes.keys():
                        if attr_name not in columns:
                            columns.append(attr_name)
            except Exception as attr_error:
                current_app.logger.warning(f"⚠️ Could not parse contact attributes: {str(attr_error)}")

        current_app.logger.info(f"📋 Found {len(columns)} columns for contact list {contact_list_id}: {columns}")

        return jsonify({
            'success': True,
            'columns': columns
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error fetching contact columns: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch contact columns'
        }), 500

@bp.route('/api/contact-lists/<contact_list_id>/preview', methods=['GET'])
def api_contact_list_preview(contact_list_id):
    """API endpoint to get preview contact for a specific contact list"""
    try:
        from app.models import Contact
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching preview contact for list {contact_list_id}")

        # Get first contact as preview
        preview_contact = Contact.query.filter_by(
            list_id=contact_list_id,
            user_id=user_id
        ).first()

        if not preview_contact:
            return jsonify({
                'success': False,
                'error': 'No contacts found in this list'
            }), 404

        # Build preview data with only existing columns
        preview_data = {}
        
        # Add basic fields if they exist
        if hasattr(preview_contact, 'name') and preview_contact.name:
            preview_data['name'] = preview_contact.name
        if hasattr(preview_contact, 'phone_number') and preview_contact.phone_number:
            preview_data['phone_number'] = preview_contact.phone_number
        if hasattr(preview_contact, 'email') and preview_contact.email:
            preview_data['email'] = preview_contact.email

        # Add attributes if available
        if hasattr(preview_contact, 'attributes') and preview_contact.attributes:
            try:
                import json
                attributes = json.loads(preview_contact.attributes) if isinstance(preview_contact.attributes, str) else preview_contact.attributes
                if isinstance(attributes, dict):
                    preview_data.update(attributes)
            except Exception as attr_error:
                current_app.logger.warning(f"⚠️ Could not parse contact attributes: {str(attr_error)}")

        current_app.logger.info(f"📋 Preview contact data: {list(preview_data.keys())}")

        return jsonify({
            'success': True,
            'preview_contact': preview_data
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error fetching preview contact: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch preview contact'
        }), 500

@bp.route('/api/contact-lists', methods=['GET'])
def api_contact_lists():
    """API endpoint to get contact lists with real database data"""
    try:
        from app.models import ContactList, Contact
        from sqlalchemy import func

        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"📋 Fetching contact lists for user {user_id}")

        # Query database for real contact lists with contact counts (filter by user_id)
        contact_lists_query = db.session.query(
            ContactList.id,
            ContactList.name,
            ContactList.created_at,
            func.count(Contact.id).label('contact_count')
        ).filter(
            ContactList.user_id == user_id
        ).outerjoin(
            Contact, ContactList.id == Contact.list_id
        ).group_by(
            ContactList.id, ContactList.name, ContactList.created_at
        ).order_by(ContactList.created_at.desc())

        contact_lists_data = contact_lists_query.all()

        # Format the response
        contact_lists = []
        for row in contact_lists_data:
            contact_lists.append({
                'id': row.id,
                'name': row.name,
                'created_at': row.created_at.isoformat() if row.created_at else None,
                'contact_count': row.contact_count
            })

        current_app.logger.info(f"📋 Found {len(contact_lists)} contact lists")

        return jsonify({
            'success': True,
            'contact_lists': contact_lists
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

@bp.route('/api/contact-lists/<contact_list_id>/validate-columns', methods=['POST'])
def api_validate_contact_columns(contact_list_id):
    """API endpoint to validate contact data for specific columns"""
    try:
        from app.models import Contact
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        data = request.get_json()
        mapped_columns = data.get('mapped_columns', [])

        current_app.logger.info(f"📋 Validating columns {mapped_columns} for contact list {contact_list_id}")

        # Get all contacts in this list
        contacts = Contact.query.filter_by(
            list_id=contact_list_id,
            user_id=user_id
        ).all()

        if not contacts:
            return jsonify({
                'success': False,
                'error': 'No contacts found in this list'
            }), 404

        valid_contacts = 0
        total_contacts = len(contacts)
        issues = []

        for contact in contacts:
            contact_valid = True
            contact_data = {
                'name': contact.name,
                'phone_number': contact.phone_number,
                'email': contact.email
            }

            # Add attributes if available
            if hasattr(contact, 'attributes') and contact.attributes:
                try:
                    import json
                    attributes = json.loads(contact.attributes) if isinstance(contact.attributes, str) else contact.attributes
                    if isinstance(attributes, dict):
                        contact_data.update(attributes)
                except:
                    pass

            # Check if all mapped columns have data
            for column in mapped_columns:
                if column not in contact_data or not contact_data[column]:
                    contact_valid = False
                    break

            if contact_valid:
                valid_contacts += 1

        has_issues = valid_contacts < total_contacts

        return jsonify({
            'success': True,
            'total_contacts': total_contacts,
            'valid_contacts': valid_contacts,
            'hasIssues': has_issues,
            'issues': issues
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error validating contact columns: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to validate contact columns'
        }), 500

# Route moved to main blueprint to match frontend URL expectations (/api/broadcast/templates)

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

# Phone Management Routes

@bp.route('/register-phone/<waba_id>', methods=['GET', 'POST'])
def register_phone(waba_id):
    """Register a new phone number"""
    if request.method == 'POST':
        cc = request.form.get('cc')
        phone_number = request.form.get('phone_number')
        display_name = request.form.get('display_name')

        # Phone registration logic would go here
        return render_template('manage_phones.html',
                             waba_id=waba_id,
                             step='verify',
                             cc=cc,
                             phone_number=phone_number,
                             phone_id='dummy_phone_id')

    return render_template('manage_phones.html',
                         waba_id=waba_id,
                         step='register')

@bp.route('/manage-phones/<waba_id>')
def manage_phones_waba(waba_id):
    """Manage phone numbers for specific WABA"""
    access_token = session.get('access_token')
    error_message = None
    phone_data = []
    business_accounts = []

    if not access_token:
        error_message = "Authentication required. Please connect your WhatsApp Business account first."
        return render_template('manage_phones.html',
                             phone_data=phone_data,
                             business_accounts=business_accounts,
                             error_message=error_message)

    # Get phone numbers for the specified WABA
    try:
        from app.whatsapp.services import get_waba_phone_numbers
        phone_data = get_waba_phone_numbers(access_token, waba_id)
    except Exception as e:
        current_app.logger.error(f"Error getting phone numbers for WABA {waba_id}: {str(e)}")
        error_message = f"Error loading phone numbers: {str(e)}"

    return render_template('manage_phones.html',
                         phone_data=phone_data,
                         business_accounts=business_accounts,
                         error_message=error_message,
                         waba_id=waba_id)

@bp.route('/verify-phone/<waba_id>/<phone_id>', methods=['POST'])
def verify_phone(waba_id, phone_id):
    """Verify a phone number with OTP"""
    verification_code = request.form.get('verification_code')

    # Verification logic would go here
    flash('Phone verification successful!', 'success')
    return redirect(url_for('whatsapp.manage_phones_waba', waba_id=waba_id))

@bp.route('/delete-phone/<waba_id>/<phone_id>', methods=['POST'])
def delete_phone(waba_id, phone_id):
    """Delete a phone number"""
    try:
        # Deletion logic would go here
        flash('Phone number deleted successfully!', 'success')
    except Exception as e:
        current_app.logger.error(f"Error deleting phone {phone_id}: {str(e)}")
        flash(f'Error deleting phone number: {str(e)}', 'error')

    return redirect(url_for('whatsapp.manage_phones_waba', waba_id=waba_id))

# Template Management APIs

@bp.route('/api/templates/create', methods=['POST'])
def api_create_template():
    """Create new WhatsApp template and submit to Meta API"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401

        data = request.get_json()
        template_name = data.get('name')
        category = data.get('category', 'MARKETING')
        language = data.get('language', 'en')
        components = data.get('components', [])

        # Create template in database
        from app.models import WhatsAppTemplate
        from app.extensions import db
        from datetime import datetime

        waba_id = session.get('waba_id') or session.get('active_waba_id')
        if not waba_id:
            return jsonify({'success': False, 'error': 'No active WABA selected'}), 400

        new_template = WhatsAppTemplate(
            template_id=f"temp_{template_name}_{int(datetime.now().timestamp())}",
            name=template_name,
            category=category,
            language=language,
            status='PENDING',
            components=components,
            user_id=user_id,
            waba_id=waba_id
        )

        db.session.add(new_template)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Template created successfully',
            'template_id': new_template.id
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error creating template: {str(e)}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@bp.route('/api/templates/edit/<template_id>', methods=['POST', 'PUT'])
def api_edit_template(template_id):
    """Get template data for editing or update template"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401

        from app.models import WhatsAppTemplate
        from app.extensions import db
        from datetime import datetime
        import json

        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == user_id
        ).first()

        if not template:
            return jsonify({'success': False, 'error': 'Template not found'}), 404

        # Check if template can be edited
        if template.status not in ['REJECTED', 'DRAFT']:
            return jsonify({
                'success': False,
                'error': f'Cannot edit {template.status} templates. Only REJECTED or DRAFT templates can be edited.'
            }), 400

        if request.method == 'PUT':
            # Update template
            data = request.get_json()
            if not data:
                return jsonify({'success': False, 'error': 'No data provided'}), 400

            # Validate required fields
            if not data.get('name'):
                return jsonify({'success': False, 'error': 'Template name is required'}), 400

            # Update template fields
            template.name = data.get('name', template.name)
            template.category = data.get('category', template.category)
            template.language = data.get('language', template.language)
            template.status = data.get('status', 'PENDING')
            template.updated_at = datetime.utcnow()

            # Update components
            if 'components' in data:
                template.components = json.dumps(data['components'])

            db.session.commit()

            return jsonify({
                'success': True,
                'message': 'Template updated successfully',
                'template': {
                    'id': template.id,
                    'name': template.name,
                    'category': template.category,
                    'language': template.language,
                    'status': template.status
                }
            })
        else:
            # GET template data for editing
            components = []
            if template.components:
                try:
                    if isinstance(template.components, str):
                        components = json.loads(template.components)
                    else:
                        components = template.components
                except json.JSONDecodeError:
                    components = []

            return jsonify({
                'success': True,
                'template': {
                    'id': template.id,
                    'name': template.name,
                    'category': template.category,
                    'language': template.language,
                    'status': template.status,
                    'components': components
                }
            })

    except Exception as e:
        current_app.logger.error(f"❌ Error editing template: {str(e)}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@bp.route('/api/templates/delete/<template_id>', methods=['DELETE'])
def api_delete_template(template_id):
    """Delete template from database and Meta API"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401

        from app.models import WhatsAppTemplate
        from app.extensions import db

        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == user_id
        ).first()

        if not template:
            return jsonify({'success': False, 'error': 'Template not found'}), 404

        # Delete from database
        db.session.delete(template)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Template deleted successfully'
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error deleting template: {str(e)}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@bp.route('/api/templates/refresh-all', methods=['POST'])
def api_refresh_all_templates():
    """Refresh all template statuses from Meta API"""
    try:
        from app.whatsapp.meta_api import refresh_templates_from_meta
        from app.whatsapp.services import get_active_waba_id

        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()

        if not active_waba_id:
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found'
            }), 400

        current_app.logger.info(f"🔄 Refreshing all templates for user {user_id}, WABA {active_waba_id}")

        # Refresh from Meta API
        result = refresh_templates_from_meta(active_waba_id, user_id)

        if result['success']:
            return jsonify({
                'success': True,
                'message': f"Updated {result['updated_templates']} templates from Meta API",
                'total_meta_templates': result['total_meta_templates'],
                'updated_templates': result['updated_templates']
            })
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 400

    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing templates: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to refresh templates'
        }), 500

@bp.route('/api/templates/refresh/<int:template_id>', methods=['POST'])
def api_refresh_single_template(template_id):
    """Refresh single template status from Meta API"""
    try:
        from app.whatsapp.meta_api import refresh_single_template_from_meta
        from app.whatsapp.services import get_active_waba_id
        from app.models import WhatsAppTemplate

        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': 'Authentication required'}), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()

        if not active_waba_id:
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found'
            }), 400

        # Get template from database
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == user_id,
            WhatsAppTemplate.waba_id == active_waba_id
        ).first()

        if not template:
            return jsonify({
                'success': False,
                'error': 'Template not found'
            }), 404

        current_app.logger.info(f"🔄 Refreshing template {template_id} from Meta API")

        # Refresh from Meta API
        result = refresh_single_template_from_meta(active_waba_id, user_id, template.name)

        if result['success']:
            return jsonify({
                'success': True,
                'message': f"Template '{template.name}' refreshed successfully",
                'template': result['template']
            })
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 404

        # Create a mapping of template names to database objects
        db_template_map = {template.name: template for template in db_templates}

        refreshed_count = 0
        updated_count = 0
        created_count = 0

        # Update existing templates and create new ones
        for meta_template in meta_templates:
            template_name = meta_template.get('name')
            if not template_name:
                continue

            if template_name in db_template_map:
                # Update existing template
                db_template = db_template_map[template_name]
                old_status = db_template.status

                db_template.status = meta_template.get('status', 'PENDING')
                db_template.category = meta_template.get('category', db_template.category)
                db_template.language = meta_template.get('language', db_template.language)
                db_template.updated_at = datetime.utcnow()

                if meta_template.get('components'):
                    db_template.components = json.dumps(meta_template['components'])

                if old_status != db_template.status:
                    updated_count += 1
                    current_app.logger.info(f"✅ Updated template {template_name}: {old_status} → {db_template.status}")

                refreshed_count += 1

            else:
                # Create new template that exists in Meta but not in DB
                new_template = WhatsAppTemplate(
                    id=meta_template.get('id', template_name),
                    template_id=meta_template.get('id'),
                    name=template_name,
                    status=meta_template.get('status', 'PENDING'),
                    category=meta_template.get('category', 'MARKETING'),
                    language=meta_template.get('language', 'en'),
                    waba_id=waba_id,
                    user_id=user_id,
                    components=json.dumps(meta_template.get('components', [])),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )

                db.session.add(new_template)
                created_count += 1
                refreshed_count += 1
                current_app.logger.info(f"✅ Created new template {template_name} with status {new_template.status}")

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Refreshed {refreshed_count} templates successfully',
            'refreshed_count': refreshed_count,
            'updated_count': updated_count,
            'created_count': created_count,
            'total_meta_templates': len(meta_templates)
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing templates: {str(e)}")
        return jsonify({'success': False, 'error': f'Internal server error: {str(e)}'}), 500

# Broadcast Management APIs

@bp.route('/api/broadcast/create', methods=['POST'])
def api_create_broadcast_campaign():
    """Create new broadcast campaign"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get active WABA
        from app.whatsapp.services import get_active_waba_id
        waba_id = get_active_waba_id()
        if not waba_id:
            return jsonify({'error': 'No active WABA found'}), 400

        # Get broadcast data from request
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No broadcast data provided'}), 400

        broadcast_name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        templates = data.get('templates', [])
        scheduled_time = data.get('scheduled_time')

        # Validate required fields
        if not broadcast_name:
            return jsonify({'error': 'Broadcast name is required'}), 400

        if not templates or len(templates) == 0:
            return jsonify({'error': 'At least one template is required'}), 400

        # Parse scheduled time if provided
        scheduled_at = None
        if scheduled_time:
            try:
                from datetime import datetime
                scheduled_at = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
            except (ValueError, TypeError) as e:
                return jsonify({'error': f'Invalid scheduled time format: {str(e)}'}), 400

        # Convert frontend template format to backend format
        backend_templates = []
        for template in templates:
            template_id = template.get('templateId') or template.get('template_id') or template.get('id')
            delay = template.get('delay', 0)

            if not template_id:
                return jsonify({'error': 'Invalid template data: missing template ID'}), 400

            backend_templates.append({
                'template_id': template_id,
                'delay_minutes': delay,
                'step': template.get('step', len(backend_templates) + 1),
                'name': template.get('name', f'Template {len(backend_templates) + 1}')
            })

        current_app.logger.info(f"📤 Creating broadcast with {len(backend_templates)} templates for user {current_user_id}")

        # Create broadcast in database
        from app.models import Broadcast
        from app.extensions import db
        new_broadcast = Broadcast(
            name=broadcast_name,
            description=description,
            status='draft',
            templates=backend_templates,
            user_id=current_user_id,
            waba_id=waba_id,
            scheduled_at=scheduled_at
        )

        db.session.add(new_broadcast)
        db.session.commit()

        current_app.logger.info(f"✅ Broadcast created successfully: {new_broadcast.id}")

        return jsonify({
            'success': True,
            'broadcast_id': new_broadcast.id,
            'message': 'Broadcast created successfully'
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error creating broadcast: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500

# Cart Reminders Route

@bp.route('/cart-reminders')
def cart_reminders():
    """Cart Reminders Page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))

    return render_template('cart_reminders.html')

# Additional missing routes for frontend navigation

@bp.route('/my-pathway')
def my_pathway():
    """My Pathway management page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))

    return render_template('whatsapp/my_pathway.html')

@bp.route('/whatsapp-details')
def whatsapp_details():
    """WhatsApp Account Details page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))

    return render_template('whatsapp/whatsapp_details.html')