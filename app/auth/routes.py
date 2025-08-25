"""
Authentication Routes
Handles OAuth, login, logout, and user management
"""
import os
from urllib.parse import urlencode
from flask import render_template, request, redirect, url_for, session, jsonify, current_app, flash
from app.auth import bp
from app.auth.models import User, UserDetails
from app.extensions import db
from app.auth.services import handle_oauth_callback, create_dynamic_redirect_uri

@bp.route('/login')
def login():
    """Display login page"""
    return render_template('auth/login.html')

@bp.route('/signup') 
def signup():
    """Display signup page"""
    return render_template('auth/signup.html')

@bp.route('/authorize')
def authorize():
    """Redirect to Meta OAuth authorization"""
    try:
        # Create dynamic redirect URI
        redirect_uri = create_dynamic_redirect_uri(request)
        
        # OAuth parameters
        params = {
            'client_id': current_app.config['META_APP_ID'],
            'redirect_uri': redirect_uri,
            'scope': current_app.config['OAUTH_SCOPE'],
            'response_type': current_app.config['OAUTH_RESPONSE_TYPE'],
            'state': 'secure_random_state'
        }
        
        oauth_url = f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(params)}"
        current_app.logger.info(f"🔗 Redirecting to OAuth URL: {oauth_url}")
        
        return redirect(oauth_url)
        
    except Exception as e:
        current_app.logger.error(f"❌ OAuth authorization error: {str(e)}")
        flash('Authorization failed. Please try again.', 'error')
        return redirect(url_for('main.index'))

@bp.route('/callback')
def callback():
    """Handle OAuth callback from Meta"""
    try:
        # Get authorization code
        code = request.args.get('code')
        error = request.args.get('error')
        
        if error:
            current_app.logger.error(f"OAuth error: {error}")
            flash(f"Authorization failed: {error}", 'error')
            return redirect(url_for('main.index'))
        
        if not code:
            flash('Authorization code not received', 'error')
            return redirect(url_for('main.index'))
        
        # Handle the OAuth callback
        result = handle_oauth_callback(code, request)
        
        if result.get('success'):
            flash('Successfully connected to WhatsApp Business!', 'success')
            return redirect(url_for('analytics.dashboard'))
        else:
            flash(f"Connection failed: {result.get('error', 'Unknown error')}", 'error')
            return redirect(url_for('main.index'))
            
    except Exception as e:
        current_app.logger.error(f"❌ OAuth callback error: {str(e)}")
        flash('Authentication failed. Please try again.', 'error')
        return redirect(url_for('main.index'))

@bp.route('/logout', methods=['POST'])
def logout():
    """Logout user"""
    try:
        session.clear()
        flash('Successfully logged out', 'success')
        return jsonify({'success': True, 'redirect': url_for('main.index')})
    except Exception as e:
        current_app.logger.error(f"❌ Logout error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})