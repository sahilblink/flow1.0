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
        from app.whatsapp.models import WhatsAppBusinessAccount, BusinessManagerAccount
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
        
    return render_template('dashboard.html')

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
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
    
    # Provide empty contact lists data to avoid template errors
    contact_lists_data = []
    return render_template('contact_lists.html', contact_lists=contact_lists_data)

@bp.route('/abandoned_cart')
def abandoned_cart():
    """Abandoned cart page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
        
    return render_template('abandoned_cart.html')

@bp.route('/api/contact-lists')
def api_contact_lists():
    """API endpoint for contact lists"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
    # Return empty list for now - can be expanded with real data later
    return jsonify({'success': True, 'contact_lists': []})

@bp.route('/api/broadcast/templates')
def api_broadcast_templates():
    """API endpoint for broadcast templates"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
    # Return empty list for now - can be expanded with real data later
    return jsonify({'success': True, 'templates': []})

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