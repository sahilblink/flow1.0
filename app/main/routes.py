"""
Main Blueprint Routes - Core application routes
Handles home page, dashboard, and general navigation
"""
from flask import render_template, session, redirect, url_for, current_app
from app.main import bp

@bp.route('/')
def index():
    """Home page - redirect based on authentication status"""
    try:
        if 'user_id' in session:
            return redirect(url_for('analytics.dashboard'))
        return render_template('index.html')
    except Exception as e:
        current_app.logger.error(f"Index route error: {str(e)}")
        return render_template('index.html')

@bp.route('/home')
def home():
    """Home page template"""
    return render_template('home.html')

@bp.route('/quick-launch')
def quick_launch():
    """Quick launch interface"""
    return render_template('quick_launch.html')

@bp.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')

@bp.route('/documentation')
def documentation():
    """Documentation page"""
    return render_template('documentation.md')