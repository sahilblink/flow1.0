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

        # Store user data - check if user is already logged in
        user_data = user_info['data']
        user = link_meta_to_existing_user(user_data, access_token)

        # Update session with access token (keep existing user session intact)
        session['access_token'] = access_token
        session['meta_user_id'] = user_data.get('id')

        # Sync Business Manager and WABA data using the correct user ID
        try:
            from app.whatsapp.sync_services import sync_user_business_data
            # Use the current session user_id if available, otherwise use the returned user
            sync_user_id = session.get('user_id', str(user.id))
            sync_result = sync_user_business_data(sync_user_id, access_token)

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

def link_meta_to_existing_user(user_data, access_token):
    """Link Meta account to existing logged-in user or create new user if no session"""
    try:
        from app.models import UserDetails, MetaOAuthLink
        from flask import session

        meta_user_id = user_data.get('id')
        meta_email = user_data.get('email', f"user_{meta_user_id}@meta.com")

        # Check if user is already logged in via session
        current_user_id = session.get('user_id')
        current_user_email = session.get('user_email')

        if current_user_id and current_user_email:
            # User is already logged in - link Meta to existing user
            current_app.logger.info(f"🔗 Linking Meta account to existing user: {current_user_email}")

            existing_user = UserDetails.query.filter_by(id=current_user_id).first()
            if existing_user:
                # Create or update Meta OAuth link
                oauth_link = MetaOAuthLink.query.filter_by(user_id=current_user_id).first()
                if not oauth_link:
                    oauth_link = MetaOAuthLink(
                        user_id=current_user_id,
                        meta_user_id=meta_user_id,
                        meta_email=meta_email,
                        linked_at=datetime.utcnow()
                    )
                    db.session.add(oauth_link)
                else:
                    oauth_link.last_token_refresh = datetime.utcnow()

                db.session.commit()
                current_app.logger.info(f"✅ Meta account linked to existing user: {existing_user.email}")
                return existing_user
            else:
                current_app.logger.warning(f"⚠️ Session user {current_user_id} not found in database")

        # No existing session - treat as new OAuth login
        current_app.logger.info(f"📝 Creating new Meta user: {meta_email}")

        # Check if Meta user already exists
        existing_user = UserDetails.query.filter_by(email=meta_email).first()

        if existing_user:
            current_app.logger.info(f"✅ Meta user already exists: {meta_email}")
            return existing_user
        else:
            # Create new Meta user
            from werkzeug.security import generate_password_hash
            import uuid

            new_user = UserDetails()
            new_user.id = str(uuid.uuid4())
            new_user.email = meta_email  
            new_user.password_hash = generate_password_hash('meta_oauth_user')
            new_user.status = 'verified'
            new_user.created_at = datetime.utcnow()
            db.session.add(new_user)

            # Create Meta OAuth link
            oauth_link = MetaOAuthLink(
                user_id=new_user.id,
                meta_user_id=meta_user_id,
                meta_email=meta_email,
                linked_at=datetime.utcnow()
            )
            db.session.add(oauth_link)
            db.session.commit()

            current_app.logger.info(f"✅ New Meta user created: {meta_email}")
            return new_user

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Link Meta user error: {str(e)}")
        raise e

def store_user_data(user_data, access_token):
    """Legacy function - now redirects to link_meta_to_existing_user"""
    return link_meta_to_existing_user(user_data, access_token)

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

def create_user_with_details(email, password, first_name=None, last_name=None, phone_number=None, status='unverified'):
    """Create new user in database with full details"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        user_id = str(uuid.uuid4())
        password_hash = generate_password_hash(password, method='pbkdf2:sha256')

        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_details (id, email, password_hash, first_name, last_name, phone_number, status, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (user_id, email, password_hash, first_name, last_name, phone_number, status, datetime.utcnow()))
        conn.commit()
        cursor.close()
        conn.close()

        return {'id': user_id, 'email': email, 'first_name': first_name, 'last_name': last_name}
    except Exception as e:
        current_app.logger.error(f"Error creating user with details: {str(e)}")
        if conn:
            conn.rollback()
            conn.close()
        return None

def create_user(email, password, status='unverified'):
    """Create new user in database"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        user_id = str(uuid.uuid4())
        password_hash = generate_password_hash(password, method='pbkdf2:sha256')

        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_details (id, email, password_hash, status, created_at) VALUES (%s, %s, %s, %s, %s)",
            (user_id, email, password_hash, status, datetime.utcnow()))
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
    """Verify password against hash - Clean approach using only Werkzeug defaults"""
    try:
        # For users with old scrypt hashes, we'll mark them for migration
        # but can't verify the password due to memory constraints
        if password_hash.startswith('scrypt:'):
            current_app.logger.info(f"Detected legacy scrypt hash - cannot verify, needs migration")
            return False
        else:
            # Use Werkzeug's standard verification (pbkdf2:sha256)
            return check_password_hash(password_hash, password)
    except Exception as e:
        current_app.logger.error(f"Password verification error: {str(e)}")
        return False

def update_user_password_hash(user_id, new_password_hash):
    """Update user's password hash in database (for migration purposes)"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE user_details SET password_hash = %s WHERE id = %s",
            (new_password_hash, user_id)
        )
        conn.commit()
        cursor.close()
        conn.close()
        current_app.logger.info(f"✅ Password hash updated for user {user_id}")
        return True
    except Exception as e:
        current_app.logger.error(f"Error updating password hash: {str(e)}")
        if conn:
            conn.rollback()
            conn.close()
        return False

def migrate_user_to_pbkdf2(user_id, new_password):
    """Migrate user from scrypt to pbkdf2:sha256 format"""
    try:
        # Generate new pbkdf2 hash (explicit method)
        new_hash = generate_password_hash(new_password, method='pbkdf2:sha256')

        # Update in database
        if update_user_password_hash(user_id, new_hash):
            current_app.logger.info(f"✅ Successfully migrated user {user_id} from scrypt to pbkdf2")
            return True
        else:
            current_app.logger.error(f"❌ Failed to migrate user {user_id} to pbkdf2")
            return False
    except Exception as e:
        current_app.logger.error(f"Error migrating user {user_id}: {str(e)}")
        return False

def update_user_status(email, status):
    """Update user status in database"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE user_details SET status = %s WHERE email = %s",
            (status, email)
        )
        rows_affected = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        
        if rows_affected > 0:
            current_app.logger.info(f"✅ User status updated to {status} for: {email}")
            return True
        else:
            current_app.logger.warning(f"⚠️ No user found to update status for: {email}")
            return False
    except Exception as e:
        current_app.logger.error(f"Error updating user status: {str(e)}")
        if conn:
            conn.rollback()
            conn.close()
        return False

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