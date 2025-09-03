"""
API Routes
General API endpoints that don't fit into specific modules
"""
import re
import requests
from flask import request, jsonify, current_app
from app.api import bp

@bp.route('/test/external-forgot-password', methods=['POST'])
def external_forgot_password():
    """Handle forgot password requests by forwarding to external API"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip().lower() if data else ''
        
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

        # Forward request to external API
        external_api_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/forgot-password'
        
        current_app.logger.info(f"🔄 Forwarding forgot password request for: {email}")
        
        response = requests.post(
            external_api_url,
            json={'email': email},
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        current_app.logger.info(f"📡 External API response: {response.status_code}")
        
        # Handle different response scenarios
        if response.status_code == 200:
            try:
                response_data = response.json()
                return jsonify({
                    'success': True,
                    'message': 'Password reset link sent successfully! Please check your email.',
                    'data': response_data
                })
            except:
                return jsonify({
                    'success': True,
                    'message': 'Password reset link sent successfully! Please check your email.'
                })
        elif response.status_code == 404:
            # Handle 404 - API endpoint not found
            current_app.logger.warning(f"⚠️ External API endpoint not found (404) for: {email}")
            return jsonify({
                'success': False,
                'error': 'Password reset service is temporarily unavailable. Please try again later or contact support.'
            }), 503
        else:
            # Try to parse error message from response
            try:
                error_data = response.json()
                error_message = error_data.get('message', error_data.get('error', 'Failed to send reset link'))
            except:
                error_message = f'Service temporarily unavailable (Status: {response.status_code})'
            
            current_app.logger.warning(f"⚠️ External API error for {email}: {error_message}")
            
            return jsonify({
                'success': False,
                'error': error_message
            }), 503

    except requests.exceptions.Timeout:
        current_app.logger.error(f"⏰ Timeout calling external forgot password API")
        return jsonify({
            'success': False,
            'error': 'Request timeout. Please try again later.'
        }), 408
        
    except requests.exceptions.ConnectionError:
        current_app.logger.error(f"🌐 Connection error calling external forgot password API")
        return jsonify({
            'success': False,
            'error': 'Unable to connect to password reset service. Please try again later.'
        }), 503
        
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"🌐 Request error calling external API: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Password reset service is temporarily unavailable. Please try again later.'
        }), 503
        
    except Exception as e:
        current_app.logger.error(f"❌ Forgot password API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An error occurred. Please try again later.'
        }), 500