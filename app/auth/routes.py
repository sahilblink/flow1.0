"""
Authentication Routes
Handles OAuth, login, logout, and user management
"""
import os
from urllib.parse import urlencode
from flask import render_template, request, redirect, url_for, session, jsonify, current_app, flash
from app.auth import bp
from app.models import UserDetails
from app.extensions import db
from app.auth.services import handle_oauth_callback, create_dynamic_redirect_uri

@bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page and handler"""
    if request.method == 'POST':
        from app.auth.services import get_user_by_email, verify_password
        
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password are required', 'error')
            return render_template('auth/login.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/login.html')

        try:
            user = get_user_by_email(email)

            if user:
                # Check if user has legacy scrypt hash that needs migration
                if user['password_hash'].startswith('scrypt:'):
                    flash('Your account uses an old password format that needs to be updated. Please use the password reset feature to create a new password.', 'error')
                    current_app.logger.info(f"🔄 User {email} needs password migration from scrypt")
                    return render_template('auth/login.html')
                
                # Verify password using clean Werkzeug approach
                if verify_password(user['password_hash'], password):
                    # Check if email is verified with external API if locally unverified
                    if user['status'] == 'unverified':
                        try:
                            # Check verification status with external API
                            import requests
                            verify_check_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/check-verification'
                            verify_response = requests.post(
                                verify_check_url,
                                json={'email': email},
                                headers={'Content-Type': 'application/json'},
                                timeout=10
                            )
                            
                            if verify_response.status_code == 200:
                                verify_data = verify_response.json()
                                if verify_data.get('verified') or verify_data.get('status') == 'verified':
                                    # User is verified externally, update local status
                                    from app.auth.services import update_user_status
                                    if update_user_status(email, 'verified'):
                                        current_app.logger.info(f"✅ Local status updated to verified for: {email}")
                                    else:
                                        current_app.logger.warning(f"⚠️ Failed to update local status for: {email}")
                                else:
                                    flash('Please verify your email before logging in. Check your inbox for the verification link.', 'error')
                                    current_app.logger.warning(f"⚠️ Login blocked - email not verified externally: {email}")
                                    return render_template('auth/login.html')
                            else:
                                flash('Please verify your email before logging in. Check your inbox for the verification link.', 'error')
                                current_app.logger.warning(f"⚠️ Login blocked - could not verify status: {email}")
                                return render_template('auth/login.html')
                        except Exception as verify_error:
                            current_app.logger.error(f"❌ Error checking verification status: {str(verify_error)}")
                            flash('Please verify your email before logging in. Check your inbox for the verification link.', 'error')
                            return render_template('auth/login.html')
                    
                    session['user_id'] = str(user['id'])  # Store UUID as string
                    session['user_email'] = user['email']
                    current_app.logger.info(f"✅ User logged in: {email}")
                    flash('Successfully logged in!', 'success')

                    # Redirect to home page after successful login
                    next_page = request.args.get('next')
                    return redirect(next_page) if next_page else redirect(url_for('main.home'))
                else:
                    flash('Invalid email or password', 'error')
                    current_app.logger.warning(f"⚠️ Failed login attempt: {email}")
            else:
                flash('Invalid email or password', 'error')
                current_app.logger.warning(f"⚠️ Failed login attempt (user not found): {email}")

        except Exception as e:
            current_app.logger.error(f"❌ Login error: {str(e)}")
            flash('Login failed. Please try again.', 'error')

    return render_template('auth/login.html')

@bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup page and handler"""
    if request.method == 'POST':
        import requests
        
        # Get form data
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        phone_number = request.form.get('phone_number', '').strip()

        # Validation
        if not email or not password:
            flash('Email and password are required', 'error')
            return render_template('auth/signup.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/signup.html')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/signup.html')

        try:
            # Prepare payload for external API
            payload = {
                "firstName": first_name,
                "lastName": last_name,
                "email": email,
                "password": password,
                "phoneNumber": phone_number,
                "platform": "Whatsapp"
            }

            current_app.logger.info(f"🔄 Calling external signup API for: {email}")

            # Call external signup API
            external_api_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/signup'
            response = requests.post(
                external_api_url,
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Accept': 'application/json'
                },
                timeout=30
            )

            current_app.logger.info(f"📡 External API response status: {response.status_code}")

            if response.status_code == 201 or response.status_code == 200:
                response_data = response.json()
                current_app.logger.info(f"✅ Signup successful for: {email}")
                
                # Store user data in local database
                try:
                    from app.auth.services import create_user_with_details
                    local_user = create_user_with_details(
                        email=email, 
                        password=password, 
                        first_name=first_name,
                        last_name=last_name,
                        phone_number=phone_number,
                        status='unverified'
                    )
                    if local_user:
                        current_app.logger.info(f"✅ User stored locally: {email}")
                    else:
                        current_app.logger.warning(f"⚠️ Failed to store user locally: {email}")
                except Exception as local_error:
                    current_app.logger.error(f"❌ Local user creation error: {str(local_error)}")
                
                flash('Account created successfully! Please check your email for verification link.', 'success')
                return redirect(url_for('auth.login'))
            else:
                # Try to parse error message from response
                try:
                    error_data = response.json()
                    error_message = error_data.get('message', error_data.get('error', 'Account creation failed'))
                except:
                    error_message = f'Account creation failed (Status: {response.status_code})'
                
                current_app.logger.warning(f"⚠️ External API error for {email}: {error_message}")
                flash(error_message, 'error')

        except requests.exceptions.Timeout:
            current_app.logger.error(f"⏰ Timeout calling external signup API for: {email}")
            flash('Request timeout. Please try again later.', 'error')
            
        except requests.exceptions.RequestException as e:
            current_app.logger.error(f"🌐 Network error calling external API for {email}: {str(e)}")
            flash('Network error. Please try again later.', 'error')
            
        except Exception as e:
            current_app.logger.error(f"❌ Signup error: {str(e)}")
            flash('Registration failed. Please try again.', 'error')

    return render_template('auth/signup.html')

@bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    """Password reset for users with legacy scrypt hashes"""
    if request.method == 'POST':
        from app.auth.services import get_user_by_email, migrate_user_to_pbkdf2
        
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not email or not new_password:
            flash('Email and new password are required', 'error')
            return render_template('auth/reset_password.html')

        if len(new_password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/reset_password.html')

        if new_password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/reset_password.html')

        try:
            user = get_user_by_email(email)
            if not user:
                flash('No account found with this email address', 'error')
                return render_template('auth/reset_password.html')

            # Only allow reset for users with scrypt hashes
            if not user['password_hash'].startswith('scrypt:'):
                flash('This account does not need password migration. Please use regular login.', 'error')
                return render_template('auth/reset_password.html')

            # Migrate user to pbkdf2
            if migrate_user_to_pbkdf2(user['id'], new_password):
                current_app.logger.info(f"✅ Successfully migrated user {email} from scrypt to pbkdf2")
                flash('Password updated successfully! You can now log in with your new password.', 'success')
                return redirect(url_for('auth.login'))
            else:
                flash('Password reset failed. Please try again.', 'error')

        except Exception as e:
            current_app.logger.error(f"❌ Password reset error: {str(e)}")
            flash('Password reset failed. Please try again.', 'error')

    return render_template('auth/reset_password.html')

@bp.route('/bm-accounts')
def bm_accounts():
    """Business Manager accounts page"""
    try:
        user_id = session.get('user_id')
        waba_options = []
        
        if user_id:
            # Get user's WABA options from session or database
            from app.whatsapp.services import get_waba_options_for_user
            waba_options = get_waba_options_for_user(user_id) if user_id else []
        
        return render_template('bm_accounts.html', waba_options=waba_options)
    except Exception as e:
        current_app.logger.error(f"❌ BM accounts page error: {str(e)}")
        return render_template('bm_accounts.html', waba_options=[], error=str(e))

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

@bp.route('/sync-business-data')
def sync_business_data():
    """Manual sync of business data"""
    try:
        user_id = session.get('user_id')
        access_token = session.get('access_token')
        
        if not user_id or not access_token:
            flash('Please log in first.', 'error')
            return redirect(url_for('main.index'))
        
        from app.whatsapp.sync_services import sync_user_business_data
        sync_result = sync_user_business_data(user_id, access_token)
        
        if sync_result['success']:
            flash(f"Successfully synced {sync_result['business_managers_synced']} Business Managers, {sync_result['wabas_synced']} WhatsApp Business Accounts, and {sync_result['phone_numbers_synced']} phone numbers.", 'success')
        else:
            error_msg = '; '.join(sync_result.get('errors', ['Unknown error']))
            flash(f"Sync completed with errors: {error_msg}", 'warning')
            
        return redirect(url_for('analytics.dashboard'))
        
    except Exception as e:
        current_app.logger.error(f"❌ Manual sync error: {str(e)}")
        flash('Sync failed. Please try again.', 'error')
        return redirect(url_for('analytics.dashboard'))

# Removed test endpoint - OAuth linking verified working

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
            return redirect('/dashboard')  # Direct path to dashboard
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
        return jsonify({'success': True, 'redirect': url_for('main.index', logout='true')})
    except Exception as e:
        current_app.logger.error(f"❌ Logout error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@bp.route('/api/auth/signin', methods=['POST'])
def api_signin():
    """API endpoint for signin (used by frontend JS)"""
    try:
        from app.auth.services import get_user_by_email, verify_password
        
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')

        if not email or not password:
            return jsonify({
                'success': False,
                'error': 'Email and password are required'
            }), 400

        user = get_user_by_email(email)
        if user and verify_password(user['password_hash'], password):
            # Create session
            session['user_id'] = str(user['id'])
            session['user_email'] = user['email']
            
            current_app.logger.info(f"✅ API signin successful: {email}")
            
            return jsonify({
                'success': True,
                'response_data': {
                    'data': {
                        'token': str(user['id']),  # Use user ID as token for now
                        'email': user['email'],
                        'status': 'active',
                        'firstName': user.get('first_name', ''),
                        'lastName': user.get('last_name', ''),
                        'phoneNumber': user.get('phone_number', '')
                    }
                }
            })
        else:
            current_app.logger.warning(f"⚠️ API signin failed: {email}")
            return jsonify({
                'success': False,
                'error': 'Invalid email or password'
            }), 401

    except Exception as e:
        current_app.logger.error(f"❌ API signin error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Sign in failed'
        }), 500

@bp.route('/api/auth/verify-email', methods=['POST'])
def verify_email():
    """API endpoint for email verification using external service"""
    try:
        import requests
        
        data = request.get_json()
        verification_key = data.get('key', '').strip()

        if not verification_key:
            return jsonify({
                'success': False,
                'error': 'Verification key is required'
            }), 400

        # Call external verification API
        external_api_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/verify'
        payload = {'key': verification_key}
        
        current_app.logger.info(f"🔑 Sending verification request with key: {verification_key[:10]}...")
        
        response = requests.post(
            external_api_url,
            json=payload,
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        current_app.logger.info(f"📡 External verification API response status: {response.status_code}")
        
        if response.status_code == 200:
            response_data = response.json()
            current_app.logger.info(f"✅ Email verification successful")
            
            # Update local user status to verified
            try:
                # Try multiple ways to extract email from external API response
                user_email = None
                
                # Method 1: Direct from data object
                if response_data.get('data', {}).get('email'):
                    user_email = response_data['data']['email']
                
                # Method 2: From top level
                elif response_data.get('email'):
                    user_email = response_data['email']
                
                # Method 3: From user object
                elif response_data.get('user', {}).get('email'):
                    user_email = response_data['user']['email']
                
                if user_email:
                    from app.auth.services import update_user_status
                    status_updated = update_user_status(user_email.lower(), 'verified')
                    if status_updated:
                        current_app.logger.info(f"✅ Local user status updated to verified for: {user_email}")
                    else:
                        current_app.logger.warning(f"⚠️ Failed to update local status for: {user_email}")
                else:
                    current_app.logger.warning("⚠️ Could not extract email from verification response")
                    current_app.logger.info(f"📄 Response data structure: {response_data}")
            except Exception as local_error:
                current_app.logger.error(f"❌ Local status update error: {str(local_error)}")
            
            return jsonify({
                'success': True,
                'message': 'Email verified successfully!',
                'data': response_data
            })
        else:
            # Try to parse error message from response
            try:
                error_data = response.json()
                error_message = error_data.get('message', error_data.get('error', 'Verification failed'))
            except:
                error_message = f'Verification failed (Status: {response.status_code})'
            
            current_app.logger.warning(f"⚠️ External verification API error: {error_message}")
            
            return jsonify({
                'success': False,
                'error': error_message
            }), response.status_code

    except requests.exceptions.Timeout:
        current_app.logger.error(f"⏰ Timeout calling external verification API")
        return jsonify({
            'success': False,
            'error': 'Request timeout. Please try again later.'
        }), 408
        
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"🌐 Network error calling external verification API: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Network error. Please try again later.'
        }), 503
        
    except Exception as e:
        current_app.logger.error(f"❌ Email verification API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An error occurred. Please try again later.'
        }), 500

@bp.route('/api/auth/verify-current-user', methods=['POST'])
def verify_current_user():
    """API endpoint to verify the current logged-in user's email status"""
    try:
        user_email = session.get('user_email')
        if not user_email:
            return jsonify({
                'success': False,
                'error': 'No user logged in'
            }), 401

        from app.auth.services import update_user_status
        status_updated = update_user_status(user_email, 'verified')
        
        if status_updated:
            current_app.logger.info(f"✅ Current user status updated to verified: {user_email}")
            return jsonify({
                'success': True,
                'message': 'User status updated to verified successfully!'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update user status'
            }), 500

    except Exception as e:
        current_app.logger.error(f"❌ Verify current user error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An error occurred while updating user status'
        }), 500

@bp.route('/api/test/external-forgot-password', methods=['POST'])
def external_forgot_password():
    """API endpoint for forgot password using external service"""
    try:
        import requests
        
        data = request.get_json()
        email = data.get('email', '').strip().lower()

        if not email:
            return jsonify({
                'success': False,
                'error': 'Email is required'
            }), 400

        # Validate email format
        import re
        email_pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        if not re.match(email_pattern, email):
            return jsonify({
                'success': False,
                'error': 'Please enter a valid email address'
            }), 400

        # Call external forgot password API
        external_api_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/forgot-password'
        payload = {'email': email}
        
        current_app.logger.info(f"🔑 Sending forgot password request for: {email}")
        
        response = requests.post(
            external_api_url,
            json=payload,
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        current_app.logger.info(f"📡 External API response status: {response.status_code}")
        
        if response.status_code == 200:
            response_data = response.json()
            current_app.logger.info(f"✅ Forgot password request successful for: {email}")
            
            return jsonify({
                'success': True,
                'message': 'Password reset link sent successfully! Please check your email.',
                'data': response_data
            })
        else:
            # Try to parse error message from response
            try:
                error_data = response.json()
                error_message = error_data.get('message', error_data.get('error', 'Failed to send reset link'))
            except:
                error_message = f'Failed to send reset link (Status: {response.status_code})'
            
            current_app.logger.warning(f"⚠️ External API error for {email}: {error_message}")
            
            return jsonify({
                'success': False,
                'error': error_message
            }), response.status_code

    except requests.exceptions.Timeout:
        current_app.logger.error(f"⏰ Timeout calling external forgot password API for: {email}")
        return jsonify({
            'success': False,
            'error': 'Request timeout. Please try again later.'
        }), 408
        
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"🌐 Network error calling external API for {email}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Network error. Please try again later.'
        }), 503
        
    except Exception as e:
        current_app.logger.error(f"❌ Forgot password API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An error occurred. Please try again later.'
        }), 500