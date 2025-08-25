"""
Shopify Routes
Handles Shopify webhooks, integration setup, and e-commerce features
"""
import json
import os
from flask import request, jsonify, current_app, render_template, session, flash, redirect, url_for
from app.shopify import bp
from app.shopify.services import verify_shopify_webhook, process_checkout_update, get_shopify_integration, create_shopify_integration
from app.extensions import db

@bp.route('/webhook/checkout/update', methods=['POST'])
def webhook_checkout_update():
    """Handle Shopify checkout update webhook"""
    try:
        # Get webhook secret from environment
        webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
        if not webhook_secret:
            current_app.logger.error("❌ SHOPIFY_WEBHOOK_SECRET not configured")
            return jsonify({'error': 'Webhook secret not configured'}), 500

        # Verify webhook signature
        if not verify_shopify_webhook(request, webhook_secret):
            current_app.logger.warning("⚠️ Invalid webhook signature")
            return jsonify({'error': 'Invalid signature'}), 401

        # Parse webhook data
        checkout_data = request.get_json()
        if not checkout_data:
            return jsonify({'error': 'No data received'}), 400

        # Process the checkout update
        success = process_checkout_update(checkout_data)
        
        if success:
            return jsonify({'status': 'success'}), 200
        else:
            return jsonify({'error': 'Processing failed'}), 500

    except Exception as e:
        current_app.logger.error(f"❌ Checkout webhook error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@bp.route('/webhook/orders/create', methods=['POST'])
def webhook_orders_create():
    """Handle Shopify order creation webhook"""
    try:
        # Get webhook secret from environment
        webhook_secret = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
        if not webhook_secret:
            current_app.logger.error("❌ SHOPIFY_WEBHOOK_SECRET not configured")
            return jsonify({'error': 'Webhook secret not configured'}), 500

        # Verify webhook signature
        if not verify_shopify_webhook(request, webhook_secret):
            current_app.logger.warning("⚠️ Invalid webhook signature")
            return jsonify({'error': 'Invalid signature'}), 401

        # Parse order data
        order_data = request.get_json()
        if not order_data:
            return jsonify({'error': 'No data received'}), 400

        current_app.logger.info(f"📦 New order received: {order_data.get('id')}")
        
        # Process order (send confirmation message, etc.)
        # In production, this would trigger WhatsApp messages
        
        return jsonify({'status': 'success'}), 200

    except Exception as e:
        current_app.logger.error(f"❌ Order webhook error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@bp.route('/integration')
def integration():
    """Shopify integration setup page"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to setup Shopify integration', 'error')
            return redirect(url_for('auth.login'))

        # Get existing integration
        integration = get_shopify_integration(user_id)
        
        return render_template('shopify_integration.html', integration=integration)
    
    except Exception as e:
        current_app.logger.error(f"❌ Shopify integration page error: {str(e)}")
        return render_template('shopify_integration.html', error=str(e))

@bp.route('/api/integration', methods=['POST'])
def api_setup_integration():
    """API endpoint to setup Shopify integration"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        data = request.get_json()
        store_name = data.get('store_name', '').strip()
        access_token = data.get('access_token', '').strip()
        webhook_secret = data.get('webhook_secret', '').strip()

        if not store_name or not access_token:
            return jsonify({
                'success': False,
                'error': 'Store name and access token are required'
            }), 400

        # Create or update integration
        integration = create_shopify_integration(
            user_id=user_id,
            store_name=store_name,
            access_token=access_token,
            webhook_secret=webhook_secret
        )

        if integration:
            return jsonify({
                'success': True,
                'message': 'Shopify integration setup successfully',
                'integration': {
                    'id': integration.id,
                    'store_name': integration.store_name,
                    'created_at': integration.created_at.isoformat()
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to setup integration'
            }), 500

    except Exception as e:
        current_app.logger.error(f"❌ Error setting up Shopify integration: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@bp.route('/api/integration', methods=['GET'])
def api_get_integration():
    """API endpoint to get Shopify integration details"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        integration = get_shopify_integration(user_id)
        
        if integration:
            return jsonify({
                'success': True,
                'integration': {
                    'id': integration.id,
                    'store_name': integration.store_name,
                    'created_at': integration.created_at.isoformat(),
                    'updated_at': integration.updated_at.isoformat()
                }
            })
        else:
            return jsonify({
                'success': True,
                'integration': None
            })

    except Exception as e:
        current_app.logger.error(f"❌ Error getting Shopify integration: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@bp.route('/api/integration', methods=['DELETE'])
def api_delete_integration():
    """API endpoint to delete Shopify integration"""
    try:
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        integration = get_shopify_integration(user_id)
        if integration:
            db.session.delete(integration)
            db.session.commit()
            
            current_app.logger.info(f"🗑️ Deleted Shopify integration for user {user_id}")
            
            return jsonify({
                'success': True,
                'message': 'Integration deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No integration found'
            }), 404

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"❌ Error deleting Shopify integration: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500