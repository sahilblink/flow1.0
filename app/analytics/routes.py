"""
Analytics Routes
Dashboard and analytics endpoints
"""
from flask import render_template, current_app, session
from app.analytics import bp
from app.analytics.services import get_dashboard_data

@bp.route('/dashboard')
def dashboard():
    """Main analytics dashboard"""
    try:
        # Get user from session
        user_email = session.get('user_email', '')
        user_id = session.get('user_id')
        selected_waba_id = session.get('waba_id')  # Get selected WABA from session
        
        if not user_email:
            # Redirect to login if not authenticated
            from flask import redirect, url_for
            return redirect(url_for('main.index'))
        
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
        
        # Debug logging for dashboard phone number lookup
        current_app.logger.info(f"🔍 Dashboard: user_id={user_id}, selected_waba_id={selected_waba_id}")
        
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
                        'waba_id': selected_waba_query.waba_id,
                        'business_name': selected_waba_query.name,
                        'phone_number': None
                    }
                    
                    # Get phone number for this WABA using the correct relationship
                    # Need to use waba_internal_id from the WABA we just found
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
        else:
            current_app.logger.info(f"📝 Dashboard: Missing user_id or selected_waba_id - user_id:{user_id}, waba_id:{selected_waba_id}")
        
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
        # Get analytics metrics
        try:
            from app.whatsapp.services import calculate_dashboard_metrics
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