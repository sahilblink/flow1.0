
"""
API Routes
General API endpoints that don't fit into specific modules
"""
import re
import requests
from flask import request, jsonify, current_app
from app.api import bp

@bp.route('/api/test/external-forgot-password', methods=['POST'])
def external_forgot_password():
    """API endpoint for forgot password using external service"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower()

        if not email:
            return jsonify({
                'success': False,
                'error': 'Email is required'
            }), 400

        # Validate email format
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
