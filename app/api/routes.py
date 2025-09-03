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
        if not data or 'email' not in data:
            return jsonify({
                'success': False,
                'error': 'Email is required'
            }), 400

        # Forward request to external API
        external_api_url = 'https://api.hustleapp.blinkrepo.in/api/accounts/forgot-password'

        response = requests.post(
            external_api_url,
            json={'email': data['email']},
            headers={'Content-Type': 'application/json'},
            timeout=30
        )

        # Return the response from external API
        return jsonify(response.json()), response.status_code

    except requests.exceptions.RequestException as e:
        current_app.logger.error(f'External API request failed: {str(e)}')
        return jsonify({
            'success': False,
            'error': f'External API request failed: {str(e)}'
        }), 500
    except Exception as e:
        current_app.logger.error(f'Server error: {str(e)}')
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500