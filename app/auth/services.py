"""
Authentication Services
Business logic for OAuth, user management, and authentication
"""
import requests
from datetime import datetime
from flask import current_app, session
from urllib.parse import urlparse
from app.extensions import db
from app.auth.models import User, UserDetails

def create_dynamic_redirect_uri(request):
    """Create dynamic redirect URI for OAuth"""
    try:
        # Get the current request URL parts
        url_parts = urlparse(request.url)
        base_url = f"{url_parts.scheme}://{url_parts.netloc}"
        redirect_uri = f"{base_url}/auth/callback"
        
        current_app.logger.info(f"🔗 Dynamic redirect URI: {redirect_uri}")
        return redirect_uri
        
    except Exception as e:
        current_app.logger.error(f"❌ Error creating redirect URI: {str(e)}")
        # Fallback to localhost for development
        return "http://localhost:5000/auth/callback"

def handle_oauth_callback(code, request):
    """Handle OAuth callback and exchange code for token"""
    try:
        redirect_uri = create_dynamic_redirect_uri(request)
        
        # Exchange code for access token
        token_url = "https://graph.facebook.com/v18.0/oauth/access_token"
        token_params = {
            'client_id': current_app.config['META_APP_ID'],
            'client_secret': current_app.config['META_APP_SECRET'],
            'redirect_uri': redirect_uri,
            'code': code
        }
        
        current_app.logger.info(f"🔄 Exchanging code for token...")
        token_response = requests.get(token_url, params=token_params)
        token_data = token_response.json()
        
        if 'access_token' not in token_data:
            error_msg = token_data.get('error', {}).get('message', 'Token exchange failed')
            current_app.logger.error(f"❌ Token exchange failed: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        access_token = token_data['access_token']
        current_app.logger.info(f"✅ Access token received: {access_token[:20]}...")
        
        # Get user info from Meta
        user_info = get_user_info(access_token)
        if not user_info.get('success'):
            return user_info
        
        # Store user data
        user_data = user_info['data']
        user = store_user_data(user_data, access_token)
        
        # Set session
        session['user_id'] = str(user.id)
        session['user_email'] = user.email
        session['access_token'] = access_token
        
        current_app.logger.info(f"✅ User authenticated: {user.email}")
        return {'success': True, 'user': user}
        
    except Exception as e:
        current_app.logger.error(f"❌ OAuth callback error: {str(e)}")
        return {'success': False, 'error': str(e)}

def get_user_info(access_token):
    """Get user information from Meta Graph API"""
    try:
        user_url = f"https://graph.facebook.com/v18.0/me?access_token={access_token}"
        user_response = requests.get(user_url)
        user_data = user_response.json()
        
        if 'error' in user_data:
            error_msg = user_data['error'].get('message', 'Failed to get user info')
            current_app.logger.error(f"❌ User info error: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        return {'success': True, 'data': user_data}
        
    except Exception as e:
        current_app.logger.error(f"❌ Get user info error: {str(e)}")
        return {'success': False, 'error': str(e)}

def store_user_data(user_data, access_token):
    """Store or update user data in database"""
    try:
        user_email = user_data.get('email', f"user_{user_data.get('id')}@meta.com")
        
        # Check if user exists (legacy table first)
        existing_user = User.query.filter_by(email=user_email).first()
        
        if existing_user:
            # Update existing user
            existing_user.meta_access_token = access_token
            existing_user.updated_at = datetime.utcnow()
        else:
            # Create new user
            existing_user = User(
                email=user_email,
                meta_access_token=access_token,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.session.add(existing_user)
        
        db.session.commit()
        current_app.logger.info(f"✅ User data stored: {user_email}")
        return existing_user
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Store user data error: {str(e)}")
        raise e