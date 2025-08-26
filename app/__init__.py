"""
Flask App Factory with Blueprint Architecture
Replaces the monolithic app.py for better modularity and performance
"""
import os
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app.extensions import db, cors
from app.config import Config


def create_app(config_class=Config):
    """Application factory pattern"""
    # Configure Flask to find templates and static files (use absolute path from project root)
    import os
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_dir = os.path.join(project_root, 'templates')
    static_dir = os.path.join(project_root, 'static')
    
    app = Flask(__name__, 
                template_folder=template_dir,
                static_folder=static_dir)
    app.config.from_object(config_class)
    
    # Apply proxy fix for Replit
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    
    # Initialize extensions
    db.init_app(app)
    cors.init_app(app)
    
    # Register Blueprints (lazy loading for better performance)
    from app.auth import bp as auth_bp
    from app.whatsapp import bp as whatsapp_bp
    from app.flowcharts import bp as flowcharts_bp
    from app.analytics import bp as analytics_bp
    from app.shopify import bp as shopify_bp
    from app.main import bp as main_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(whatsapp_bp, url_prefix='/whatsapp')
    app.register_blueprint(flowcharts_bp, url_prefix='/flowcharts')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')
    app.register_blueprint(shopify_bp, url_prefix='/shopify')
    
    # Context processors
    @app.context_processor
    def inject_global_vars():
        """Make common variables available to all templates"""
        try:
            from flask import session
            from app.whatsapp.services import get_waba_options_for_user, get_active_waba_id
            
            user_id = session.get('user_id')
            user_email = session.get('user_email', '')
            waba_options = get_waba_options_for_user(user_id) if user_id else []
            active_waba_id = get_active_waba_id()
            
            return dict(
                waba_id=active_waba_id,
                active_waba_id=active_waba_id,
                waba_options=waba_options,
                user_email=user_email
            )
        except Exception as e:
            app.logger.error(f"Context processor error: {str(e)}")
            return dict(waba_id=None, active_waba_id=None, waba_options=[], user_email='')
    
    # Initialize database
    with app.app_context():
        try:
            # Import all models to ensure they're registered
            from models import UserDetails, FlowchartTemplate, BusinessAccount, ChatLog, TestPathwayChatLog, AnalyticsData, ShopifyIntegration
            from app.whatsapp.models import ChatLog as WhatsAppChatLog, UserSession, BusinessAccount as WhatsAppBusinessAccount
            from app.whatsapp.models import BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber, WhatsAppTemplate, Broadcast, ContactList, Contact
            
            # Create tables
            db.create_all()
            app.logger.info("✅ Database tables created successfully")
            
        except Exception as e:
            app.logger.error(f"❌ Database initialization error: {str(e)}")
    
    return app