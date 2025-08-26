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
        
        if not user:
            return {'success': False, 'error': 'Failed to store user data'}

        # Set session
        session['user_id'] = str(user.id)
        session['user_email'] = user.email
        session['access_token'] = access_token

        current_app.logger.info(f"✅ OAuth callback successful for user: {user.email}")

        # Sync business data in background
        try:
            from app.whatsapp.sync_services import sync_user_business_data
            sync_result = sync_user_business_data(str(user.id), access_token)
            current_app.logger.info(f"📊 Business data sync result: {sync_result}")
        except Exception as sync_error:
            current_app.logger.warning(f"⚠️ Business data sync failed: {str(sync_error)}")

        return {'success': True, 'user_id': str(user.id)}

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
        from app.extensions import db
        from werkzeug.security import generate_password_hash

        email = user_data.get('email')
        user_id = user_data.get('id')

        if not email or not user_id:
            current_app.logger.error(f"❌ Missing required user data: email={email}, id={user_id}")
            return None

        # Check if user exists
        from app.auth.models import UserDetails
        user = UserDetails.query.filter_by(email=email).first()

        if not user:
            # Create new user with Meta data
            user = UserDetails(
                email=email,
                password_hash=generate_password_hash('meta_oauth_user'),  # Placeholder for OAuth users
                status='verified'  # OAuth users are pre-verified
            )
            db.session.add(user)

        # Update user status if needed
        if user.status == 'unverified':
            user.status = 'verified'

        db.session.commit()
        current_app.logger.info(f"✅ User data stored: {email}")

        return user

    except Exception as e:
        current_app.logger.error(f"❌ Store user data error: {str(e)}")
        db.session.rollback()
        return None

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