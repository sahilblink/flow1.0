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
        
        return render_template('dashboard.html', 
                             user_email=user_email,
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
        return render_template('analytics.html')
    except Exception as e:
        current_app.logger.error(f"❌ Analytics error: {str(e)}")
        return render_template('analytics.html', error=str(e))