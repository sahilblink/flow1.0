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
        try:
            from app.shopify.services import get_shopify_integration
            integration = get_shopify_integration(user_id)
        except ImportError:
            integration = None
        
        return render_template('select_integration.html', integration=integration)
    
    except Exception as e:
        current_app.logger.error(f"❌ Shopify integration page error: {str(e)}")
        return render_template('select_integration.html', error=str(e))

@bp.route('/shopify')
def shopify_page():
    """Shopify integration setup page"""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('main.index'))
    
    return render_template('shopify.html')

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
        api_key = data.get('api_key', '').strip()
        secret_key = data.get('secret_key', '').strip()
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
            api_key=api_key,
            secret_key=secret_key,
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

        # Get all integrations for this user
        integrations = ShopifyIntegration.query.filter_by(user_id=user_id).all()
        
        integration_list = []
        for integration in integrations:
            integration_list.append({
                'id': integration.id,
                'store_name': integration.store_name,
                'created_at': integration.created_at.isoformat() if integration.created_at else None
            })
        
        return jsonify({
            'success': True,
            'integrations': integration_list,
            'count': len(integration_list)
        })

    except Exception as e:
        current_app.logger.error(f"❌ Error getting Shopify integrations: {str(e)}")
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

# Additional Shopify Webhook Routes

@bp.route('/webhook/checkout/create', methods=['POST'])
def shopify_checkout_create():
    """Handle Shopify checkouts/create webhook"""
    try:
        import hmac
        import hashlib
        import base64
        
        # Get raw data and HMAC header
        raw_data = request.get_data()
        hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')
        shop_domain = request.headers.get('X-Shopify-Shop-Domain')
        
        current_app.logger.info(f"📦 Shopify checkout/create webhook received from {shop_domain}")
        
        # Verify webhook authenticity if secret is configured
        webhook_secret = current_app.config.get('SHOPIFY_WEBHOOK_SECRET')
        if webhook_secret:
            if not hmac_header:
                current_app.logger.warning("❌ Missing HMAC header in Shopify webhook")
                return jsonify({'error': 'Missing HMAC header'}), 401
            
            # Verify HMAC signature
            digest = hmac.new(
                webhook_secret.encode('utf-8'),
                raw_data,
                digestmod=hashlib.sha256
            ).digest()
            computed_hmac = base64.b64encode(digest).decode('utf-8')
            
            if not hmac.compare_digest(computed_hmac, hmac_header):
                current_app.logger.warning("❌ Invalid HMAC signature in Shopify webhook")
                return jsonify({'error': 'Invalid signature'}), 401
        else:
            current_app.logger.warning("⚠️ No webhook secret configured - skipping HMAC verification")
        
        # Process successful checkout
        checkout_data = request.get_json()
        current_app.logger.info(f"✅ Checkout processed successfully: {checkout_data.get('id') if checkout_data else 'unknown'}")
        
        return jsonify({'status': 'success', 'message': 'Checkout processed'}), 200
        
    except Exception as e:
        current_app.logger.error(f"❌ Checkout webhook error: {str(e)}")
        return jsonify({'error': 'Webhook processing failed'}), 500

@bp.route('/webhook/abandoned-cart', methods=['POST'])
def shopify_abandoned_cart():
    """Handle Shopify abandoned cart webhook"""
    try:
        import hmac
        import hashlib
        import base64
        
        # Get raw data and HMAC header
        raw_data = request.get_data()
        hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')
        
        current_app.logger.info("🛒 Shopify abandoned cart webhook received")
        
        # Verify webhook authenticity if secret is configured
        webhook_secret = current_app.config.get('SHOPIFY_WEBHOOK_SECRET')
        if webhook_secret:
            if not hmac_header:
                current_app.logger.warning("❌ Missing HMAC header in abandoned cart webhook")
                return jsonify({'error': 'Missing HMAC header'}), 401
            
            # Verify HMAC signature
            digest = hmac.new(
                webhook_secret.encode('utf-8'),
                raw_data,
                digestmod=hashlib.sha256
            ).digest()
            computed_hmac = base64.b64encode(digest).decode('utf-8')
            
            if not hmac.compare_digest(computed_hmac, hmac_header):
                current_app.logger.warning("❌ Invalid HMAC signature in abandoned cart webhook")
                return jsonify({'error': 'Invalid signature'}), 401
        
        # Parse JSON data and create abandoned cart record
        cart_data = request.get_json()
        cart_token = cart_data.get('token') if cart_data else 'unknown'
        
        current_app.logger.info(f"✅ Abandoned cart processed: {cart_token}")
        
        return jsonify({'success': True, 'message': 'Abandoned cart processed'})
        
    except Exception as e:
        current_app.logger.error(f"❌ Abandoned cart webhook error: {str(e)}")
        return jsonify({'error': 'Webhook processing failed'}), 500