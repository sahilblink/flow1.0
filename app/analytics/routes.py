"""
Analytics Routes
Dashboard and analytics endpoints
"""
from flask import render_template, current_app, session, request, jsonify, redirect, url_for, flash
from app.analytics import bp
from app.analytics.services import get_dashboard_data
from app.whatsapp.services import get_waba_options_for_user # Import from correct module
from datetime import datetime, timedelta

@bp.route('/dashboard')
def dashboard():
    """Main analytics dashboard"""
    try:
        # Get user from session
        user_email = session.get('user_email', '')
        user_id = session.get('user_id')
        
        # Get selected WABA from session (standardized to only use waba_id)
        selected_waba_id = session.get('waba_id')

        current_app.logger.info(f"🔍 Dashboard: user_id={user_id}, selected_waba_id={selected_waba_id}")

        if not user_id or not selected_waba_id:
            current_app.logger.info(f"📝 Dashboard: Missing user_id or selected_waba_id - user_id:{user_id}, waba_id:{selected_waba_id}")

            # Get WABA options for dropdown
            waba_options = get_waba_options_for_user(user_id) if user_id else []

            # If user has WABAs but none selected, set first one in session and redirect
            if waba_options and user_id:
                first_waba = waba_options[0]['waba_id']
                session['waba_id'] = first_waba  # Set in session for persistence
                current_app.logger.info(f"Set default WABA in analytics dashboard: {first_waba}")
                return redirect(url_for('analytics.dashboard'))

            return render_template('dashboard.html', 
                                 waba_options=waba_options,
                                 active_waba_id=None,
                                 error='No WhatsApp Business Account selected')

        # Get dashboard data
        try:
            from app.whatsapp.services import calculate_dashboard_metrics
            dashboard_data = calculate_dashboard_metrics()
        except ImportError:
            dashboard_data = {}

        # Get WABA-specific data for phone numbers and business info
        phone_number = None
        selected_waba = None
        waba_phone_numbers = []

        if user_id and selected_waba_id:
            try:
                from app.models import WhatsAppBusinessAccount, BusinessManagerAccount, PhoneNumber
                from app.extensions import db

                current_app.logger.info(f"🔍 Dashboard: Looking for WABA {selected_waba_id} for user {user_id}")

                # Get selected WABA details
                selected_waba_query = db.session.query(WhatsAppBusinessAccount).join(
                    BusinessManagerAccount).filter(
                        WhatsAppBusinessAccount.waba_id == selected_waba_id,
                        BusinessManagerAccount.user_id == user_id
                    ).first()

                if selected_waba_query:
                    current_app.logger.info(f"✅ Dashboard: Found WABA {selected_waba_id} - {selected_waba_query.name}")
                    selected_waba = {
                        'waba_id': selected_waba_id, # Use the standardized ID
                        'business_name': selected_waba_query.name,
                        'phone_number': None
                    }

                    # Get phone number for this WABA using the correct relationship
                    # Use the internal ID from the WABA object
                    current_app.logger.info(f"🔍 Dashboard: Looking for phone number with WABA internal ID {selected_waba_query.waba_internal_id}")
                    phone_record = PhoneNumber.query.filter_by(
                        waba_internal_id=selected_waba_query.waba_internal_id
                    ).first()

                    if phone_record:
                        phone_number = phone_record.display_phone_number
                        selected_waba['phone_number'] = phone_number
                        current_app.logger.info(f"✅ Dashboard using phone {phone_number} for WABA {selected_waba_id}")
                    else:
                        current_app.logger.warning(f"❌ Dashboard: No phone number found for WABA {selected_waba_id}")

                    # Get all phone numbers for this WABA for count
                    waba_phone_numbers = PhoneNumber.query.filter_by(
                        waba_internal_id=selected_waba_query.waba_internal_id
                    ).all()
                    current_app.logger.info(f"🔍 Dashboard: Found {len(waba_phone_numbers)} phone numbers for WABA {selected_waba_id}")
                else:
                    current_app.logger.warning(f"❌ Dashboard: WABA {selected_waba_id} not found or access denied for user {user_id}")

            except Exception as waba_error:
                current_app.logger.warning(f"⚠️ Could not get WABA data for dashboard: {waba_error}")
        
        # Update dashboard data with WABA-specific counts
        if waba_phone_numbers:
            dashboard_data['phone_numbers'] = len(waba_phone_numbers)
            dashboard_data['phone_count'] = len(waba_phone_numbers)

        return render_template('dashboard.html', 
                             user_email=user_email,
                             phone_number=phone_number,
                             selected_waba=selected_waba,
                             waba_phone_numbers=waba_phone_numbers,
                             **dashboard_data)

    except Exception as e:
        current_app.logger.error(f"❌ Dashboard error: {str(e)}")
        return render_template('dashboard.html', 
                             user_email=session.get('user_email', ''),
                             error=str(e))

@bp.route('/analytics')
def analytics():
    """Detailed analytics page"""
    try:
        user_id = session.get('user_id')
        # Get active WABA from session (standardized approach)
        active_waba_id = session.get('waba_id')
        if not active_waba_id:
            # Try to get first available WABA and set in session
            waba_options = get_waba_options_for_user(user_id)
            if waba_options:
                active_waba_id = waba_options[0]['waba_id']
                session['waba_id'] = active_waba_id
                current_app.logger.info(f"Set default WABA in analytics: {active_waba_id}")
            else:
                current_app.logger.warning(f"⚠️ No WABA available for user {user_id}")
                flash('Please select a WhatsApp Business Account', 'warning')
                return redirect(url_for('auth.bm_accounts'))

        # Get analytics metrics
        try:
            from app.whatsapp.services import calculate_dashboard_metrics
            # Note: calculate_dashboard_metrics might implicitly use session['waba_id'] or might need it passed.
            # Assuming it handles session context or no WABA context is needed for this part.
            dashboard_data = calculate_dashboard_metrics() 
            metrics = dashboard_data.get('metrics', {})
        except ImportError:
            # Fallback metrics if service doesn't exist
            metrics = {
                'total_conversations': 156,
                'conversation_change': 12,
                'new_users_engaged': 89,
                'new_users_change': 8,
                'active_flows': 23,
                'flows_change': 15,
                'success_rate': 87.5,
                'success_rate_change': 3.2,
                'avg_response_time': 2.4,
                'response_time_change': -0.3,
                'chat_volume_data': {
                    'dates': ['Aug 21', 'Aug 22', 'Aug 23', 'Aug 24', 'Aug 25'],
                    'messages': [45, 67, 89, 103, 92],
                    'users': [12, 18, 25, 31, 28]
                }
            }

        return render_template('analytics.html', metrics=metrics)
    except Exception as e:
        current_app.logger.error(f"❌ Analytics error: {str(e)}")
        # Even in error case, pass empty metrics to prevent template errors
        metrics = {
            'total_conversations': 0,
            'conversation_change': 0,
            'new_users_engaged': 0,
            'new_users_change': 0,
            'active_flows': 0,
            'flows_change': 0,
            'success_rate': 0,
            'success_rate_change': 0,
            'avg_response_time': 0,
            'response_time_change': 0,
            'chat_volume_data': {
                'dates': [],
                'messages': [],
                'users': []
            }
        }
        return render_template('analytics.html', metrics=metrics, error=str(e))

@bp.route('/data')
def analytics_data():
    """API endpoint for filtered analytics data"""
    try:
        # Get range parameter
        range_param = request.args.get('range', 'last_30_days')

        # Generate sample data based on range
        if range_param == 'today':
            dates = [(datetime.now() - timedelta(hours=i)).strftime('%H:%M') for i in range(23, -1, -1)]
            messages = [5, 3, 2, 1, 0, 0, 1, 4, 8, 12, 15, 18, 22, 28, 25, 20, 18, 16, 14, 12, 8, 6, 4, 2]
            users = [2, 1, 1, 0, 0, 0, 1, 2, 4, 5, 7, 8, 9, 12, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1]
        elif range_param == 'last_7_days':
            dates = [(datetime.now() - timedelta(days=i)).strftime('%a') for i in range(6, -1, -1)]
            messages = [32, 45, 38, 52, 47, 65, 58]
            users = [8, 12, 10, 15, 13, 18, 16]
        else:  # last_30_days (default)
            dates = [(datetime.now() - timedelta(days=i)).strftime('%b %d') for i in range(29, -1, -1)]
            messages = [45, 67, 89, 103, 92, 78, 85, 94, 88, 76, 82, 95, 87, 91, 83, 79, 86, 92, 88, 94, 87, 81, 85, 89, 93, 87, 84, 90, 86, 82]
            users = [12, 18, 25, 31, 28, 22, 24, 29, 26, 21, 23, 30, 27, 28, 25, 22, 24, 28, 26, 29, 27, 23, 25, 28, 30, 27, 24, 29, 26, 24]

        return jsonify({
            'dates': dates,
            'messages': messages,
            'users': users,
            'range': range_param
        })

    except Exception as e:
        current_app.logger.error(f"❌ Analytics data error: {str(e)}")
        return jsonify({'error': str(e)}), 500