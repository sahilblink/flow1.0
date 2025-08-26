"""
Authentication Services
Business logic for OAuth, user management, and authentication
"""
import os
import uuid
import psycopg2
import psycopg2.extras
import requests
from datetime import datetime
from flask import current_app, session, flash, redirect, url_for
from urllib.parse import urlparse
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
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
        
        # Sync Business Manager and WABA data
        try:
            from app.whatsapp.sync_services import sync_user_business_data
            sync_result = sync_user_business_data(str(user.id), access_token)
            
            if sync_result['success']:
                current_app.logger.info(f"✅ Business data synced: {sync_result['business_managers_synced']} BMs, {sync_result['wabas_synced']} WABAs, {sync_result['phone_numbers_synced']} phones")
            else:
                current_app.logger.warning(f"⚠️ Business data sync partial failure: {sync_result.get('errors', [])}")
                
        except Exception as sync_error:
            current_app.logger.error(f"❌ Business data sync error: {str(sync_error)}")
            # Don't fail authentication if sync fails - user can still use the system
        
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
        
        # Store user data in UserDetails table (main user table)
        from app import db
        from models import UserDetails
        existing_user = UserDetails.query.filter_by(email=user_email).first()
        
        if existing_user:
            # User exists, use existing record
            pass  # OAuth users don't need meta_access_token stored in UserDetails
        else:
            # Create new user in UserDetails table
            from werkzeug.security import generate_password_hash
            import uuid
            
            existing_user = UserDetails()
            existing_user.id = str(uuid.uuid4())
            existing_user.email = user_email
            existing_user.password_hash = generate_password_hash('meta_oauth_user')  # Temporary password for OAuth users
            existing_user.status = 'verified'  # OAuth users are pre-verified
            existing_user.created_at = datetime.utcnow()
            db.session.add(existing_user)
        
        db.session.commit()
        current_app.logger.info(f"✅ User data stored: {user_email}")
        return existing_user
        
    except Exception as e:
        from app import db
        db.session.rollback()
        current_app.logger.error(f"❌ Store user data error: {str(e)}")
        raise e

# Traditional Email/Password Authentication Functions

def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL not found in environment variables")

        # Parse the database URL
        url_parts = urlparse(database_url)

        conn = psycopg2.connect(
            host=url_parts.hostname,
            port=url_parts.port,
            database=url_parts.path[1:],  # Remove leading slash
            user=url_parts.username,
            password=url_parts.password)
        return conn
    except Exception as e:
        current_app.logger.error(f"Database connection error: {str(e)}")
        return None

def get_user_by_email(email):
    """Get user by email from database"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute("SELECT * FROM user_details WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return user
    except Exception as e:
        current_app.logger.error(f"Error fetching user: {str(e)}")
        if conn:
            conn.close()
        return None

def create_user(email, password):
    """Create new user in database"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        user_id = str(uuid.uuid4())
        password_hash = generate_password_hash(password)

        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_details (id, email, password_hash, created_at) VALUES (%s, %s, %s, %s)",
            (user_id, email, password_hash, datetime.utcnow()))
        conn.commit()
        cursor.close()
        conn.close()

        return {'id': user_id, 'email': email}
    except Exception as e:
        current_app.logger.error(f"Error creating user: {str(e)}")
        if conn:
            conn.rollback()
            conn.close()
        return None

def verify_password(password_hash, password):
    """Verify password against hash"""
    return check_password_hash(password_hash, password)

def get_current_user():
    """Get current authenticated user"""
    if 'user_id' in session:
        user_id = session['user_id']
        conn = get_db_connection()
        if not conn:
            return None

        try:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cursor.execute("SELECT * FROM user_details WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()
            return user
        except Exception as e:
            current_app.logger.error(f"Error fetching current user: {str(e)}")
            if conn:
                conn.close()
            return None
    return None

def login_required(f):
    """Decorator to require user authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please sign in to access this page.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function