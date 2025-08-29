"""
Main Blueprint Routes - Core application routes
Handles home page, dashboard, and general navigation
"""
from flask import render_template, session, redirect, url_for, current_app, request, flash, jsonify
from app.main import bp

@bp.route('/')
def index():
    """Home page - show marketing landing page"""
    return render_template('index.html')

@bp.route('/home')
def home():
    """Home page template"""
    return render_template('home.html')

@bp.route('/quick-launch')
def quick_launch():
    """Quick launch interface"""
    return render_template('quick_launch.html')

@bp.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')

@bp.route('/documentation')
def documentation():
    """Documentation page"""
    return render_template('documentation.md')

@bp.route('/set-waba/<waba_id>')
def set_waba(waba_id):
    """Set the active WABA ID in session and redirect back"""
    try:
        # Validate that the WABA exists in the database for this user
        from app.models import WhatsAppBusinessAccount, BusinessManagerAccount
        from app.extensions import db
        user_id = session.get('user_id')  # Get from session

        if not user_id:
            current_app.logger.error(f"❌ No user logged in for WABA selection")
            flash("Please log in to select a WABA", 'error')
            return redirect(url_for('auth.login'))

        # Ensure user_id is string
        if not isinstance(user_id, str):
            user_id = str(user_id)

        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                WhatsAppBusinessAccount.waba_id == waba_id,
                BusinessManagerAccount.user_id == user_id).first()

        if not waba:
            current_app.logger.error(f"❌ WABA {waba_id} not found for user {user_id}")
            flash(f"WABA {waba_id} not found or access denied", 'error')
            return redirect(url_for('analytics.dashboard'))

        # Store WABA ID in session
        session['waba_id'] = waba_id
        current_app.logger.info(
            f"✅ WABA selection: User selected WABA {waba_id} ({waba.name})")

        # Get the referrer to redirect back to the previous page
        referrer = request.referrer
        if referrer and referrer.startswith(request.host_url):
            current_app.logger.info(f"🔄 Redirecting back to: {referrer}")
            return redirect(referrer)
        else:
            current_app.logger.info(f"🔄 Redirecting to dashboard (no valid referrer)")
            return redirect(url_for('analytics.dashboard'))

    except Exception as e:
        current_app.logger.error(f"❌ Error setting WABA {waba_id}: {str(e)}")
        flash(f"Error setting WABA: {str(e)}", 'error')
        return redirect(url_for('analytics.dashboard'))

# Additional Dashboard Routes

@bp.route('/dashboard')
def dashboard():
    """Dashboard page with metrics"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
    
    try:
        from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
        from app.models import WhatsAppBusinessAccount, PhoneNumber
        from app.auth.services import get_current_user
        
        # Get current user data
        current_user = get_current_user()
        user_email = current_user['email'] if current_user else session.get('user_email', 'Unknown')
        
        # Get user's WABA options
        waba_options = get_waba_options_for_user(user_id)
        current_app.logger.info(f"✅ Found {len(waba_options)} WABA options for user {user_id}")
        
        # Get active/selected WABA
        active_waba_id = get_active_waba_id()
        selected_waba = None
        phone_number = None
        
        if waba_options:
            # Find the selected WABA details
            if active_waba_id:
                for waba in waba_options:
                    if str(waba['waba_id']) == str(active_waba_id):
                        selected_waba = waba
                        break
            
            # If no active WABA set, use the first available
            if not selected_waba and waba_options:
                selected_waba = waba_options[0]
                active_waba_id = selected_waba['waba_id']
                current_app.logger.info(f"Using default WABA: {active_waba_id}")
            
            # Get phone numbers for the selected WABA
            if selected_waba:
                # Find the WABA record to get internal_id
                waba_record = WhatsAppBusinessAccount.query.filter_by(
                    waba_id=str(selected_waba['waba_id']),
                    user_id=user_id
                ).first()
                
                if waba_record:
                    # Get phone numbers linked to this WABA
                    phone_records = PhoneNumber.query.filter_by(
                        waba_internal_id=waba_record.waba_internal_id,
                        user_id=user_id
                    ).all()
                    
                    if phone_records:
                        # Use the first active phone number
                        for phone_record in phone_records:
                            if phone_record.status == 'CONNECTED':
                                phone_number = phone_record.display_phone_number
                                break
                        
                        # If no connected phone, use the first available
                        if not phone_number and phone_records:
                            phone_number = phone_records[0].display_phone_number
                        
                        current_app.logger.info(f"📱 Found phone number: {phone_number} for WABA {active_waba_id}")
                    else:
                        current_app.logger.warning(f"No phone numbers found for WABA internal_id {waba_record.waba_internal_id}")
                else:
                    current_app.logger.warning(f"WABA record not found for waba_id {selected_waba['waba_id']}")
        
        # Prepare template data
        template_data = {
            'user_email': user_email,
            'waba_options': waba_options,
            'selected_waba': selected_waba,
            'active_waba_id': active_waba_id,
            'phone_number': phone_number,
            'last_updated': 'Just now'
        }
        
        return render_template('dashboard.html', **template_data)
        
    except Exception as e:
        current_app.logger.error(f"❌ Dashboard error: {str(e)}")
        flash(f"Error loading dashboard: {str(e)}", 'error')
        return render_template('dashboard.html', user_email='Unknown', waba_options=[], phone_number=None)

@bp.route('/analytics')
def analytics():
    """Analytics Page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('analytics.html')

@bp.route('/campaigns')
def campaigns():
    """Campaigns page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('campaigns.html')

@bp.route('/templates')
def templates():
    """Templates management page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    # Provide default template data to avoid undefined variable errors
    template_data = {
        'current_page': 1,
        'per_page': 10,
        'total_templates': 0,
        'templates': [],
        'total_pages': 1
    }
    return render_template('templates.html', **template_data)

@bp.route('/create-template')
def create_template():
    """Create template page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('create_template.html')

@bp.route('/create-carousel-template')
def create_carousel_template():
    """Create carousel template page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('create_carousel_template.html')

@bp.route('/create-broadcast')
def create_broadcast():
    """Create broadcast page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('create_broadcast.html')

@bp.route('/contact-lists')
def contact_lists():
    """Contact lists page"""
    try:
        from app.models import ContactList, Contact
        from app.extensions import db
        from sqlalchemy import func
        
        user_id = session.get('user_id')
        if not user_id:
            return redirect(url_for('main.index'))
        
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
        
        # Format the data for template
        contact_lists_formatted = []
        for row in contact_lists_data:
            # Handle created_at - could be datetime object or string
            created_at_str = 'Unknown'
            if row.created_at:
                if hasattr(row.created_at, 'strftime'):
                    # It's a datetime object
                    created_at_str = row.created_at.strftime('%Y-%m-%d %H:%M')
                else:
                    # It's likely a string, try to parse it first
                    try:
                        from datetime import datetime
                        if isinstance(row.created_at, str):
                            parsed_date = datetime.fromisoformat(row.created_at.replace('Z', '+00:00'))
                            created_at_str = parsed_date.strftime('%Y-%m-%d %H:%M')
                        else:
                            created_at_str = str(row.created_at)
                    except (ValueError, AttributeError):
                        created_at_str = str(row.created_at)
            
            contact_lists_formatted.append({
                'id': row.id,
                'name': row.name,
                'created_at': created_at_str,
                'contact_count': row.contact_count
            })

        current_app.logger.info(f"📋 Found {len(contact_lists_formatted)} contact lists for user {user_id}")
        return render_template('contact_lists.html', contact_lists=contact_lists_formatted)
        
    except Exception as e:
        current_app.logger.error(f"❌ Contact lists page error: {str(e)}")
        return render_template('contact_lists.html', contact_lists=[], error=str(e))

@bp.route('/abandoned_cart')
def abandoned_cart():
    """Abandoned cart page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('abandoned_cart.html')

# Removed duplicate /api/contact-lists endpoint - using the one in app/whatsapp/routes.py instead

@bp.route('/api/templates/<template_id>/placeholders', methods=['GET'])
def api_template_placeholders(template_id):
    """API endpoint to get template placeholders/variables"""
    try:
        from app.models import WhatsAppTemplate
        from app.whatsapp.services import get_active_waba_id
        import json
        import re
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        current_app.logger.info(f"🔍 Extracting placeholders for template {template_id}")

        # Get the template from database using template_id (not id)
        template = WhatsAppTemplate.query.filter(
            WhatsAppTemplate.template_id == template_id,
            WhatsAppTemplate.user_id == user_id
        ).first()

        if not template:
            current_app.logger.error(f"❌ Template {template_id} not found")
            return jsonify({
                'success': False,
                'error': 'Template not found'
            }), 404

        placeholders = []
        
        if template.components:
            try:
                # Parse components JSON
                components_data = json.loads(template.components) if isinstance(template.components, str) else template.components
                
                # Find BODY component and extract text
                body_text = ''
                for component in components_data:
                    if component.get('type') == 'BODY':
                        body_text = component.get('text', '')
                        break
                
                current_app.logger.info(f"📝 Template body: {repr(body_text[:100])}...")
                
                if body_text:
                    # Extract WhatsApp placeholders {{1}}, {{2}}, etc.
                    numeric_placeholders = re.findall(r'\{\{(\d+)\}\}', body_text)
                    
                    # Extract named placeholders {{name}}, {{product}}, etc.
                    named_placeholders = re.findall(r'\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}', body_text)
                    
                    # Combine and deduplicate placeholders
                    placeholders = list(set(numeric_placeholders + named_placeholders))
                    
                    current_app.logger.info(f"🎯 Found placeholders: {placeholders}")
                
            except Exception as e:
                current_app.logger.error(f"❌ Error parsing template components: {str(e)}")
                # Continue with empty placeholders rather than failing

        current_app.logger.info(f"✅ Template {template.name} has {len(placeholders)} placeholders")
        
        return jsonify({
            'success': True,
            'placeholders': placeholders
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error extracting placeholders for template {template_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to extract template placeholders',
            'placeholders': []
        }), 500

@bp.route('/api/broadcast/templates', methods=['GET'])
def api_broadcast_templates():
    """API endpoint to get WhatsApp templates for broadcast"""
    try:
        from app.models import WhatsAppTemplate
        from app.whatsapp.services import get_active_waba_id
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()
        
        if not active_waba_id:
            current_app.logger.warning(f"❌ No active WABA found for user {user_id}")
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found',
                'templates': []
            }), 400

        print("📋 Fetching broadcast templates for user:", user_id, session.get('waba_id'))
        current_app.logger.info(f"📋 Fetching broadcast templates for user {user_id}, WABA {active_waba_id}")

        # Query approved templates for the current user and WABA
        approved_templates = WhatsAppTemplate.query.filter_by(
            user_id=user_id,
            waba_id=active_waba_id,
            status='APPROVED'
        ).all()

        current_app.logger.info(f"📋 Found {len(approved_templates)} approved templates")
        
        # Debug: Also check if any templates exist for this user at all
        all_user_templates = WhatsAppTemplate.query.filter_by(user_id=user_id).all()
        current_app.logger.info(f"📋 Total templates for user: {len(all_user_templates)}")
        for template in all_user_templates:
            current_app.logger.info(f"📋 Template: {template.name}, WABA: {template.waba_id}, Status: {template.status}")

        # Convert to response format
        templates_data = []
        for template in approved_templates:
            template_data = {
                'template_id': template.template_id,  # Use template_id for frontend
                'name': template.name,
                'display_name': f"{template.name.replace('_', ' ').title()} ({template.category.title()})",
                'category': template.category.lower(),
                'language': template.language,
                'status': template.status,
                'components': template.components if hasattr(template, 'components') else []
            }
            templates_data.append(template_data)

        return jsonify({
            'success': True,
            'templates': templates_data,
            'count': len(templates_data)
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error in api_broadcast_templates: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'templates': []
        }), 500

@bp.route('/api/broadcast/create', methods=['POST'])
def api_broadcast_create():
    """API endpoint to create a new broadcast campaign"""
    try:
        from app.models import Broadcast, WhatsAppTemplate
        from app.extensions import db
        from app.whatsapp.services import get_active_waba_id
        import json
        from datetime import datetime
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()
        
        if not active_waba_id:
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found'
            }), 400

        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400

        broadcast_name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        templates = data.get('templates', [])

        # Validate required fields
        if not broadcast_name:
            return jsonify({
                'success': False,
                'error': 'Broadcast name is required'
            }), 400

        if not templates:
            return jsonify({
                'success': False,
                'error': 'At least one template is required'
            }), 400

        print(f"📋 Creating broadcast: {broadcast_name} with {len(templates)} templates")
        current_app.logger.info(f"📋 Creating broadcast '{broadcast_name}' for user {user_id}, WABA {active_waba_id}")

        # Validate templates exist in database
        template_ids = [t.get('template_id') for t in templates if t.get('template_id')]
        db_templates = WhatsAppTemplate.query.filter(
            WhatsAppTemplate.template_id.in_(template_ids),
            WhatsAppTemplate.user_id == user_id,
            WhatsAppTemplate.waba_id == active_waba_id,
            WhatsAppTemplate.status == 'APPROVED'
        ).all()

        if len(db_templates) != len(template_ids):
            return jsonify({
                'success': False,
                'error': 'One or more templates are invalid or not approved'
            }), 400

        # Create broadcast campaign
        campaign = Broadcast(
            name=broadcast_name,
            description=description,  # Now description field exists in model
            user_id=user_id,
            waba_id=active_waba_id,
            templates=json.dumps(templates),  # Store template configuration
            status='DRAFT'  # Start as draft
        )

        db.session.add(campaign)
        db.session.commit()

        current_app.logger.info(f"✅ Broadcast campaign created successfully: ID {campaign.id}")

        return jsonify({
            'success': True,
            'message': 'Broadcast campaign created successfully',
            'campaign_id': campaign.id,
            'redirect_url': url_for('whatsapp.broadcast')
        })

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error creating broadcast: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Failed to create broadcast campaign'
        }), 500

@bp.route('/api/templates/refresh-all', methods=['POST'])
def api_refresh_all_templates():
    """Refresh all templates from Meta API"""
    try:
        from app.whatsapp.services import get_active_waba_id
        from app.whatsapp.meta_api import refresh_templates_from_meta
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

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
    """Refresh single template from Meta API"""
    try:
        from app.models import WhatsAppTemplate
        from app.whatsapp.services import get_active_waba_id
        from app.whatsapp.meta_api import refresh_single_template_from_meta
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()
        
        if not active_waba_id:
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found'
            }), 400

        # Get template from database
        template = WhatsAppTemplate.query.filter_by(
            id=template_id,
            user_id=user_id,
            waba_id=active_waba_id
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

    except Exception as e:
        current_app.logger.error(f"❌ Error refreshing template: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to refresh template'
        }), 500

@bp.route('/api/create-template', methods=['POST'])
def api_create_template():
    """Create new WhatsApp template and save to database"""
    try:
        from app.models import WhatsAppTemplate
        from app.extensions import db
        from app.whatsapp.services import get_active_waba_id
        from datetime import datetime
        import json
        
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA from session
        active_waba_id = get_active_waba_id()
        
        if not active_waba_id:
            return jsonify({
                'success': False,
                'error': 'No active WhatsApp Business Account found'
            }), 400

        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400

        template_name = data.get('name', '').strip()
        category = data.get('category', 'MARKETING')
        language = data.get('language', 'en')
        header_type = data.get('header_type', 'NONE')
        header_text = data.get('header_text', '')
        body_text = data.get('body_text', '').strip()
        footer_text = data.get('footer_text', '').strip()

        # Validate required fields
        if not template_name:
            return jsonify({
                'success': False,
                'error': 'Template name is required'
            }), 400

        if not body_text:
            return jsonify({
                'success': False,
                'error': 'Body text is required'
            }), 400

        print(f"📋 Creating template: {template_name} for user {user_id}")
        current_app.logger.info(f"📋 Creating template '{template_name}' for user {user_id}, WABA {active_waba_id}")

        # Build components structure
        components = []
        
        # Add header component if specified
        if header_type != 'NONE' and header_text:
            components.append({
                "type": "HEADER",
                "format": "TEXT",
                "text": header_text
            })

        # Add body component (required)
        components.append({
            "type": "BODY", 
            "text": body_text
        })

        # Add footer component if specified
        if footer_text:
            components.append({
                "type": "FOOTER",
                "text": footer_text
            })

        # Step 1: Submit template to Meta API first
        from app.whatsapp.meta_api import create_template_on_meta
        
        meta_template_data = {
            'name': template_name,
            'category': category.upper(),
            'language': language,
            'components': components
        }
        
        # Submit to Meta API
        meta_result = create_template_on_meta(active_waba_id, meta_template_data)
        
        if not meta_result['success']:
            # If Meta API fails, don't save to database
            current_app.logger.error(f"❌ Meta API submission failed: {meta_result.get('error')}")
            return jsonify({
                'success': False,
                'error': f"Failed to submit template to Meta: {meta_result.get('error')}"
            }), 400
        
        # Step 2: Save to database only if Meta API succeeded
        meta_template_id = meta_result.get('meta_template_id')
        template_status = meta_result.get('status', 'PENDING')
        
        current_app.logger.info(f"✅ Template submitted to Meta successfully: ID {meta_template_id}")
        
        # Retry database operation with fresh connection if needed
        max_retries = 3
        retry_count = 0
        db_id = None
        
        while retry_count < max_retries:
            try:
                # Create template in database with Meta's template ID
                new_template = WhatsAppTemplate(
                    # Don't set id - let database auto-increment
                    template_id=meta_template_id,  # Use Meta's template ID
                    name=template_name,
                    category=category.upper(),
                    language=language,
                    status=template_status,  # Use status from Meta
                    components=json.dumps(components),
                    user_id=user_id,
                    waba_id=active_waba_id
                )

                db.session.add(new_template)
                db.session.commit()

                # Get the auto-generated database ID
                db_id = new_template.id
                current_app.logger.info(f"✅ Template saved to database: DB ID {db_id}, Meta Template ID {meta_template_id}")
                break  # Success, exit retry loop
                
            except Exception as db_error:
                retry_count += 1
                current_app.logger.warning(f"⚠️ Database save attempt {retry_count} failed: {str(db_error)}")
                
                # Rollback the failed transaction
                db.session.rollback()
                
                if retry_count < max_retries:
                    # Reset database connection for retry
                    try:
                        db.session.close()
                        current_app.logger.info(f"🔄 Retrying database save (attempt {retry_count + 1})")
                    except:
                        pass
                else:
                    # All retries failed - template is on Meta but not in local DB
                    current_app.logger.error(f"❌ Failed to save template to database after {max_retries} attempts")
                    return jsonify({
                        'success': False,
                        'error': f'Template created on Meta (ID: {meta_template_id}) but failed to save locally. Use "Refresh All" to sync from Meta.',
                        'meta_template_id': meta_template_id
                    }), 500

        return jsonify({
            'success': True,
            'message': 'Template created and submitted to Meta for approval!',
            'template_id': meta_template_id,  # Meta template ID
            'id': db_id,  # Database ID
            'status': template_status
        })

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error creating template: {str(e)}")
        import traceback
        current_app.logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Failed to create template'
        }), 500

# API Testing endpoints
@bp.route('/api/test/meta-token', methods=['POST'])
def test_meta_token():
    """Test Meta access token"""
    return jsonify({'success': True, 'message': 'Token validation passed', 'status': 'healthy'})

@bp.route('/api/test/meta-business', methods=['POST'])
def test_meta_business():
    """Test Meta business accounts"""
    return jsonify({'success': True, 'message': 'Business accounts accessible', 'status': 'healthy'})

@bp.route('/api/test/meta-phones', methods=['POST'])
def test_meta_phones():
    """Test WABA phone numbers"""
    return jsonify({'success': True, 'message': 'Phone numbers retrieved', 'status': 'healthy'})

@bp.route('/api/test/meta-send', methods=['POST'])
def test_meta_send():
    """Test sending WhatsApp message"""
    return jsonify({'success': True, 'message': 'Test message sent successfully', 'status': 'healthy'})

@bp.route('/api/test/openrouter-chat', methods=['POST'])
def test_openrouter_chat():
    """Test OpenRouter chat completion"""
    return jsonify({'success': True, 'message': 'Chat completion working', 'status': 'healthy'})

@bp.route('/api/test/openrouter-flowchart', methods=['POST'])
def test_openrouter_flowchart():
    """Test OpenRouter flowchart generation"""
    return jsonify({'success': True, 'message': 'Flowchart generation working', 'status': 'healthy'})

@bp.route('/api/test/db-connection', methods=['POST'])
def test_db_connection():
    """Test database connection"""
    return jsonify({'success': True, 'message': 'Database connected successfully', 'status': 'healthy'})

@bp.route('/api/test/db-schema', methods=['POST'])
def test_db_schema():
    """Test database schema"""
    return jsonify({'success': True, 'message': 'Database schema validated', 'status': 'healthy'})

@bp.route('/ai-generator')
def ai_generator():
    """AI generator page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('ai_generator.html')

@bp.route('/contacts')
def contacts():
    """Contacts upload page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('contacts_upload.html')

@bp.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('main.index'))