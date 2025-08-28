"""
Application Configuration
Centralized configuration management for all environments
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration class"""
    
    # Flask Core
    SECRET_KEY = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')
    
    # Database
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Database connection settings - optimized for NeonDB
    if DATABASE_URL.startswith('sqlite'):
        SQLALCHEMY_ENGINE_OPTIONS = {}
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_recycle": 300,  # Recycle connections every 5 minutes
            "pool_pre_ping": True,  # Test connections before use
            "pool_size": 10,  # Connection pool size
            "max_overflow": 20,  # Additional connections beyond pool_size
            "pool_timeout": 30,  # Timeout for getting connection from pool
            "connect_args": {
                "connect_timeout": 10,  # TCP connection timeout
                "sslmode": "require",  # Force SSL for security
                "application_name": "blink_ai_whatsapp"  # App identifier for monitoring
            }
        }
    
    # Meta/WhatsApp API Configuration
    META_APP_ID = os.environ.get('META_APP_ID', '426361686419846')
    META_APP_SECRET = os.environ.get('META_APP_SECRET', 'your-app-secret-here')
    WABA_ID = os.environ.get('WABA_ID', '733982826276092')
    PHONE_NUMBER_ID = os.environ.get('PHONE_NUMBER_ID', 'your-phone-id-here')
    META_ACCESS_TOKEN = os.environ.get('META_ACCESS_TOKEN', 'YOUR_FRESH_TOKEN_HERE')
    VERIFY_TOKEN = os.environ.get('VERIFY_TOKEN', 'default_verify_token')
    META_VERIFY_TOKEN = os.environ.get('META_VERIFY_TOKEN', VERIFY_TOKEN)
    
    # AI Configuration
    OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', 'your-openrouter-key-here')
    
    # OAuth Configuration
    OAUTH_SCOPE = "business_management,whatsapp_business_management,whatsapp_business_messaging"
    OAUTH_RESPONSE_TYPE = "code"
    
    # Shopify Configuration
    SHOPIFY_WEBHOOK_SECRET = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
    FLASK_API_BASE_URL = os.environ.get('FLASK_API_BASE_URL', 'http://0.0.0.0:5000')
    
    # Application Settings
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    @staticmethod
    def init_app(app):
        """Initialize configuration for the app"""
        pass

class DevelopmentConfig(Config):
    DEBUG = True
    
class ProductionConfig(Config):
    DEBUG = False
    
class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}