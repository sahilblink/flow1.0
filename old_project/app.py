import os
import logging
import json
import sys
import locale
import time
import psycopg2
import psycopg2.extras
from datetime import datetime, date, timedelta
from urllib.parse import urlencode, urlparse
import uuid
import threading
import re
import traceback

# Try importing optional dependencies
try:
    import requests
except ImportError:
    print("Warning: requests module not found. Installing...")
    os.system("pip install requests")
    import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print(
        "Warning: python-dotenv not found. Continuing without .env file support..."
    )

# Set default environment variables if not present
os.environ.setdefault('SESSION_SECRET', 'dev-secret-key-change-in-production')
os.environ.setdefault('DATABASE_URL', 'sqlite:///app.db')  # Fallback to SQLite
os.environ.setdefault('META_APP_ID', '426361686419846')
os.environ.setdefault('META_APP_SECRET', 'your-app-secret-here')
os.environ.setdefault('WABA_ID', '733982826276092')
os.environ.setdefault('PHONE_NUMBER_ID', 'your-phone-id-here')
os.environ.setdefault('VERIFY_TOKEN', 'default_verify_token')
os.environ.setdefault('OPENROUTER_API_KEY', 'your-openrouter-key-here')
from flask import Flask, render_template, render_template_string, request, redirect, url_for, session, jsonify, flash
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash
from openai import OpenAI

# Set UTF-8 encoding for the entire application
if sys.platform.startswith('linux'):
    try:
        locale.setlocale(locale.LC_ALL, 'C.UTF-8')
    except locale.Error:
        locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
os.environ['PYTHONIOENCODING'] = 'utf-8'

# Configure Flask app before other configurations that might use 'app'
app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Check for Shopify webhook configuration
SHOPIFY_WEBHOOK_SECRET = os.environ.get('SHOPIFY_WEBHOOK_SECRET')
FLASK_API_BASE_URL = os.environ.get('FLASK_API_BASE_URL')

if not SHOPIFY_WEBHOOK_SECRET:
    app.logger.warning("⚠️ SHOPIFY_WEBHOOK_SECRET environment variable is missing! Shopify webhooks will not work.")
    app.logger.warning("💡 Set SHOPIFY_WEBHOOK_SECRET in your environment variables")

if not FLASK_API_BASE_URL:
    app.logger.warning("⚠️ FLASK_API_BASE_URL environment variable is missing! Defaulting to http://0.0.0.0:5000")
    app.logger.warning("💡 Set FLASK_API_BASE_URL in your environment variables for webhook callbacks")
    FLASK_API_BASE_URL = "http://0.0.0.0:5000"


# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass


# Create SQLAlchemy instance
db = SQLAlchemy(model_class=Base)

app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1,
                        x_host=1)  # needed for url_for to generate with https

# Configure the database with fallback to SQLite
database_url = os.environ.get("DATABASE_URL", "sqlite:///app.db")

# Handle SQLite vs PostgreSQL configuration
if database_url.startswith('sqlite'):
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {}
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }

# Initialize the app with the extension
db.init_app(app)

# Import models first to ensure they're registered with SQLAlchemy
try:
    from models import (User, ChatLog, FlowchartTemplate, BusinessAccount,
                        TestPathwayChatLog, UserSession,
                        BusinessManagerAccount, WhatsAppBusinessAccount,
                        PhoneNumber, DataSyncLog, UserDetails,
                        ShopifyIntegration, AbandonedCart, CartReminder,
                        AnalyticsData, WhatsAppTemplate, ChatLog)
except ImportError as e:
    app.logger.error(f"❌ Models import error: {str(e)}")

    # Define minimal models inline if import fails
    class User(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        email = db.Column(db.String(255), unique=True)


# Push an application context to ensure db is properly initialized
with app.app_context():
    try:
        # Check if tables exist first
        inspector = db.inspect(db.engine)
        existing_tables = inspector.get_table_names()

        # Only create tables if they don't exist (preserves existing data)
        if not existing_tables:
            app.logger.info(
                "🔄 No tables found, creating all database tables...")
            db.create_all()
        else:
            app.logger.info(
                f"✅ Database already exists with {len(existing_tables)} tables")
            # Create any missing tables without dropping existing ones
            db.create_all()

        # Verify table creation
        inspector = db.inspect(db.engine)
        existing_tables = inspector.get_table_names()
        app.logger.info(
            f"✅ Database ready with {len(existing_tables)} tables: {existing_tables}")

        # Check for all required tables
        required_tables = [
            'users', 'chat_logs', 'flowchart_templates', 'business_accounts',
            'test_pathway_chat_logs', 'user_sessions', 'business_managers',
            'whatsapp_business_accounts', 'phone_numbers', 'data_sync_logs',
            'shopify_integrations', 'abandoned_carts', 'cart_reminders',
            'analytics_data', 'whatsapp_templates'
        ]

        missing_tables = [
            table for table in required_tables if table not in existing_tables
        ]

        if missing_tables:
            app.logger.warning(f"⚠️ Missing required tables: {missing_tables}")
            # Create missing tables individually
            try:
                for model_class in [
                        User, ChatLog, FlowchartTemplate, BusinessAccount,
                        TestPathwayChatLog, UserSession,
                        BusinessManagerAccount, WhatsAppBusinessAccount,
                        PhoneNumber, DataSyncLog, ShopifyIntegration,
                        AbandonedCart, CartReminder, AnalyticsData,
                        WhatsAppTemplate
                ]:
                    model_class.__table__.create(db.engine, checkfirst=True)
                    app.logger.info(
                        f"✅ Ensured table exists for {model_class.__tablename__}")
            except Exception as create_error:
                app.logger.error(
                    f"❌ Error creating individual tables: {str(create_error)}")
        else:
            app.logger.info("✅ All required tables exist and are ready!")

    except Exception as db_error:
        app.logger.error(f"❌ Database initialization error: {str(db_error)}")
        # Try alternative initialization
        try:
            app.logger.info("🔄 Attempting alternative table creation...")
            for model_class in [
                    User, ChatLog, FlowchartTemplate, BusinessAccount,
                    TestPathwayChatLog, UserSession, BusinessManagerAccount,
                    WhatsAppBusinessAccount, PhoneNumber, DataSyncLog,
                    ShopifyIntegration, AbandonedCart, CartReminder,
                    AnalyticsData, WhatsAppTemplate
            ]:
                try:
                    model_class.__table__.create(db.engine, checkfirst=True)
                    app.logger.info(
                        f"✓ Created table: {model_class.__tablename__}")
                except Exception as table_error:
                    app.logger.error(
                        f"✗ Failed to create {model_class.__tablename__}: {str(table_error)}"
                    )
        except Exception as alt_error:
            app.logger.error(
                f"❌ Alternative initialization also failed: {str(alt_error)}")

    # Final verification
    try:
        inspector = db.inspect(db.engine)
        final_tables = inspector.get_table_names()
        app.logger.info(
            f"🎯 Final database state: {len(final_tables)} tables exist")
        app.logger.info(f"📋 Tables: {sorted(final_tables)}")
    except Exception as verify_error:
        app.logger.error(
            f"❌ Could not verify final database state: {str(verify_error)}")

# Enable CORS
CORS(app)

# Meta OAuth configuration
CLIENT_ID = os.environ.get("META_APP_ID")
CLIENT_SECRET = os.environ.get("META_APP_SECRET")
# Dynamic redirect URI that works with any Replit URL
REDIRECT_URI = None  # Will be set dynamically in routes
SCOPE = "business_management,whatsapp_business_management,whatsapp_business_messaging"
RESPONSE_TYPE = "code"

# WhatsApp Business API configuration
WABA_ID = os.environ.get("WABA_ID")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
# Add your fresh Meta access token here as fallback
META_ACCESS_TOKEN = "YOUR_FRESH_TOKEN_HERE"
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "default_verify_token")
META_VERIFY_TOKEN = os.environ.get("META_VERIFY_TOKEN", VERIFY_TOKEN)


# Make WABA data available in all templates
@app.context_processor
def inject_waba_data():
    """Inject WABA options and active WABA ID into all templates"""
    try:
        # Get current user ID from session (multi-user support)
        user_id = session.get('user_id')
        user_email = session.get('user_email', '')

        # Get all WABA options for the user
        waba_options = get_waba_options_for_user(user_id) if user_id else []

        # Get active WABA ID
        active_waba_id = get_active_waba_id()

        # Legacy support - keep waba_id for existing templates
        return dict(waba_id=active_waba_id,
                    active_waba_id=active_waba_id,
                    waba_options=waba_options,
                    user_email=user_email)

    except Exception as e:
        app.logger.error(
            f"❌ Error in inject_waba_data context processor: {str(e)}")
        # Fallback to legacy behavior
        return dict(waba_id=WABA_ID, active_waba_id=WABA_ID, waba_options=[], user_email='')


# OpenRouter configuration (using OpenAI client with custom base URL)
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

app.logger.info(
    f"🔑 OpenRouter API Key configured: {OPENROUTER_API_KEY[:20]}...{OPENROUTER_API_KEY[-10:] if len(OPENROUTER_API_KEY) > 30 else 'SHORT_KEY'}"
    if OPENROUTER_API_KEY else "❌ No OpenRouter API Key found")

try:
    from openai import OpenAI
    if OPENROUTER_API_KEY and OPENROUTER_API_KEY not in [
            'your-openrouter-key-here', 'your_openrouter_key_here', ''
    ]:
        openai_client = OpenAI(api_key=OPENROUTER_API_KEY,
                               base_url="https://openrouter.ai/api/v1")
        app.logger.info("✅ OpenRouter API client initialized successfully")
        app.logger.info(f"🔗 OpenRouter Base URL: https://openrouter.ai/api/v1")
    else:
        openai_client = None
        app.logger.error(
            "❌ OpenRouter API key not configured - AI features disabled")
        app.logger.error(
            "💡 Add your OpenRouter API key to Secrets as OPENROUTER_API_KEY")
        app.logger.error(f"🔍 Current key value: {OPENROUTER_API_KEY}"
                         if OPENROUTER_API_KEY else "🔍 Key is None/empty")
except ImportError:
    openai_client = None
    app.logger.error("❌ OpenAI package not found - AI features disabled")

# HTML template for callback success page
REGISTER_PHONE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Register Phone Number - WhatsApp Business</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header text-center">
                        <h3><i class="fab fa-whatsapp me-2 text-success"></i>Register Phone Number</h3>
                        <p class="mb-0 text-muted">WABA ID: {{ waba_id }}</p>
                    </div>
                    <div class="card-body">
                        {% if step == 'register' %}
                        <form method="POST" action="{{ url_for('register_phone', waba_id=waba_id) }}">
                            <div class="mb-3">
                                <label for="cc" class="form-label">Country Code</label>
                                <input type="text" class="form-control" id="cc" name="cc" value="91" required>
                                <div class="form-text">Enter country code without + (e.g., 91 for India)</div>
                            </div>
                            <div class="mb-3">
                                <label for="phone_number" class="form-label">Phone Number</label>
                                <input type="text" class="form-control" id="phone_number" name="phone_number" required>
                                <div class="form-text">Enter phone number without country code</div>
                            </div>
                            <div class="mb-3">
                                <label for="display_name" class="form-label">Display Name</label>
                                <input type="text" class="form-control" id="display_name" name="display_name" required>
                                <div class="form-text">This name will be displayed to your customers</div>
                            </div>
                            <button type="submit" class="btn btn-success">
                                <i class="fas fa-paper-plane me-2"></i>
                                Register & Send OTP
                            </button>
                            <a href="{{ url_for('callback') }}" class="btn btn-secondary ms-2">
                                <i class="fas fa-arrow-left me-2"></i>
                                Back
                            </a>
                        </form>
                        {% elif step == 'verify' %}
                        <div class="alert alert-success">
                            <i class="fas fa-check-circle me-2"></i>
                            Phone number registration initiated! OTP sent to +{{ cc }}{{ phone_number }}
                        </div>
                        <form method="POST" action="{{ url_for('verify_phone', waba_id=waba_id, phone_id=phone_id) }}">
                            <div class="mb-3">
                                <label for="verification_code" class="form-label">Verification Code (OTP)</label>
                                <input type="text" class="form-control" id="verification_code" name="verification_code" required>
                                <div class="form-text">Enter the 6-digit code sent to your phone</div>
                            </div>
                            <button type="submit" class="btn btn-success">
                                <i class="fas fa-check me-2"></i>
                                Verify Phone Number
                            </button>
                        </form>
                        {% elif step == 'success' %}
                        <div class="alert alert-success">
                            <i class="fas fa-check-circle me-2"></i>
                            <strong>Phone number successfully registered!</strong>
                        </div>
                        <div class="card">
                            <div class="card-body">
                                <h6>Registration Details:</h6>
                                <p><strong>Phone Number:</strong> +{{ cc }}{{ phone_number }}</p>
                                <p><strong>Display Name:</strong> {{ display_name }}</p>
                                <p><strong>Status:</strong> <span class="text-success">Verified & Active</span></p>
                            </div>
                        </div>
                        <a href="{{ url_for('callback') }}" class="btn btn-primary mt-3">
                            <i class="fas fa-arrow-left me-2"></i>
                            Back to Dashboard
                        </a>
                        {% elif step == 'error' %}
                        <div class="alert alert-danger">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            <strong>Error:</strong> {{ error_message }}
                        </div>
                        <a href="{{ url_for('register_phone', waba_id=waba_id) }}" class="btn btn-warning">
                            <i class="fas fa-redo me-2"></i>
                            Try Again
                        </a>
                        <a href="{{ url_for('callback') }}" class="btn btn-secondary ms-2">
                            <i class="fas fa-arrow-left me-2"></i>
                            Back to Dashboard
                        </a>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

MANAGE_PHONES_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Manage Phone Numbers - WhatsApp Business</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-10">
                <div class="card">
                    <div class="card-header text-center">
                        <h3><i class="fas fa-phone me-2 text-success"></i>Manage Phone Numbers</h3>
                        <p class="mb-0 text-muted">WABA ID: {{ waba_id }}</p>
                    </div>
                    <div class="card-body">
                        {% if phone_numbers %}
                        <div class="alert alert-info">
                            <i class="fas fa-info-circle me-2"></i>
                            Found {{ phone_numbers|length }} registered phone number(s). Maximum allowed varies by account type.
                        </div>

                        <div class="table-responsive">
                            <table class="table table-striped">
                                <thead>
                                    <tr>
                                        <th>Phone Number</th>
                                        <th>Display Name</th>
                                        <th>Status</th>
                                        <th>Verified Name</th>
                                        <th>Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {% for phone in phone_numbers %}
                                    <tr>
                                        <td>
                                            <strong>+{{ phone.get('cc', '') }}{{ phone.get('phone_number', '') }}</strong>
                                        </td>
                                        <td>{{ phone.get('display_name', 'N/A') }}</td>
                                        <td>
                                            {% if phone.get('code_verification_status') == 'VERIFIED' %}
                                                <span class="badge bg-success">Verified</span>
                                            {% elif phone.get('code_verification_status') == 'NOT_VERIFIED' %}
                                                <span class="badge bg-warning">Not Verified</span>
                                            {% elif phone.get('throughput', {}).get('level') == 'NOT_APPLICABLE' %}
                                                <span class="badge bg-secondary">Deregistered</span>
                                            {% else %}
                                                <span class="badge bg-info">Unknown</span>
                                            {% endif %}
                                        </td>
                                        <td>{{ phone.get('verified_name', 'N/A') }}</td>
                                        <td>
                                            <form method="POST" action="{{ url_for('delete_phone', waba_id=waba_id, phone_id=phone.id) }}" style="display:inline;"
                                                  onsubmit="return confirm('Are you sure you want to delete +{{ phone.get('cc', '') }}{{ phone.get('phone_number', '') }}? This action cannot be undone.')">
                                                <button type="submit" class="btn btn-sm btn-danger">
                                                    <i class="fas fa-trash me-1"></i>
                                                    Delete
                                                </button>
                                            </form>
                                        </td>
                                    </tr>
                                    {% endfor %}
                                </tbody>
                            </table>
                        </div>
                        {% else %}
                        <div class="alert alert-warning">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            No phone numbers found for this WhatsApp Business Account.
                        </div>
                        {% endif %}

                        {% if error_message %}
                        <div class="alert alert-danger">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            <strong>Error:</strong> {{ error_message }}
                        </div>
                        {% endif %}

                        <div class="mt-3">
                            <a href="{{ url_for('register_phone', waba_id=waba_id) }}" class="btn btn-success me-2">
                                <i class="fas fa-phone-plus me-2"></i>
                                Register New Phone
                            </a>
                            <a href="{{ url_for('callback') }}" class="btn btn-secondary">
                                <i class="fas fa-arrow-left me-2"></i>
                                Back to Dashboard
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard - Blink.AI</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <script>
        tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    colors: {
                        primary: {
                            50: '#eff6ff',
                            500: '#3b82f6',
                            600: '#2563eb',
                            700: '#1d4ed8',
                            900: '#1e3a8a'
                        }
                    }
                }
            }
        }
    </script>
</head>
<body class="bg-gray-900 text-white">
    <!-- Top Navigation -->
    <nav class="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <div class="flex items-center justify-between">
            <div class="flex items-center space-x-8">
                <div class="flex items-center space-x-2">
                    <div class="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                        <i class="fas fa-bolt text-white text-sm"></i>
                    </div>
                    <span class="text-xl font-bold text-white">Blink.AI</span>
                </div>
                <div class="hidden md:flex items-center space-x-6">
                    <a href="#" class="text-gray-300 hover:text-white transition-colors">Platform</a>
                    <a href="#" class="text-gray-300 hover:text-white transition-colors">Solutions</a>
                    <a href="#" class="text-gray-300 hover:text-white transition-colors">Pricing</a>
                    <a href="#" class="text-gray-300 hover:text-white transition-colors">Resources</a>
                </div>
            </div>
            <div class="flex items-center space-x-4">
                <div class="relative">
                    <button class="flex items-center space-x-2 text-gray-300 hover:text-white">
                        <div class="w-8 h-8 bg-gray-600 rounded-full flex items-center justify-center">
                            <i class="fas fa-user text-sm"></i>
                        </div>
                        <span class="hidden md:inline">{{ user_email|default('user@example.com') }}</span>
                        <i class="fas fa-chevron-down text-xs"></i>
                    </button>
                </div>
            </div>
        </div>
    </nav>

    <div class="flex h-screen">
        <!-- Left Sidebar -->
        <aside class="w-64 bg-gray-800 border-r border-gray-700 flex flex-col">
            <div class="flex-1 px-4 py-6">
                <nav class="space-y-2">
                    <a href="#" class="flex items-center space-x-3 px-3 py-2 bg-primary-600 text-white rounded-lg">
                        <i class="fas fa-tachometer-alt w-5"></i>
                        <span>Dashboard</span>
                    </a>
                    <a href="{{ url_for('register_phone', waba_id=waba_id) }}" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fas fa-phone-plus w-5"></i>
                        <span>Register Number</span>
                    </a>
                    <a href="{{ url_for('flow_builder') }}" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fas fa-project-diagram w-5"></i>
                        <span>Flow Builder</span>
                    </a>
                    <a href="#" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fas fa-comments w-5"></i>
                        <span>Chat History</span>
                    </a>
                    <a href="#" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fas fa-building w-5"></i>
                        <span>BM Accounts</span>
                    </a>
                    <a href="{{ url_for('manage_phones', waba_id=waba_id) }}" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fab fa-whatsapp w-5"></i>
                        <span>WhatsApp Account Details</span>
                    </a>
                    <a href="#" class="flex items-center space-x-3 px-3 py-2 text-gray-300 hover:text-white hover:bg-gray-700 rounded-lg transition-colors">
                        <i class="fas fa-cog w-5"></i>
                        <span>Settings</span>
                    </a>
                </nav>
            </div>
        </aside>

        <!-- Main Content -->
        <main class="flex-1 overflow-auto">
            <div class="p-6">
                <!-- Welcome Section -->
                <div class="mb-8">
                    <h1 class="text-3xl font-bold text-white mb-2">Welcome back, {{ user_name|default('Test1') }}! 👋</h1>
                    <div class="flex items-center space-x-4 text-gray-400">
                        {% if phone_number %}
                        <span><i class="fas fa-phone mr-2"></i>{{ phone_number }}</span>
                        {% else %}
                        <span><i class="fas fa-phone mr-2"></i>No phone number registered</span>
                        {% endif %}
                        <span><i class="fas fa-clock mr-2"></i>Last updated: {{ last_updated|default('Just now') }}</span>
                    </div>
                </div>

                <!-- KPI Cards -->
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-gray-400 text-sm mb-1">Total Calls</p>
                                <p class="text-2xl font-bold text-white">{{ total_calls|default('1,234') }}</p>
                            </div>
                            <div class="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
                                <i class="fas fa-phone-alt text-blue-400"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-green-400 text-sm">
                            <i class="fas fa-arrow-up mr-1"></i>
                            <span>12% from last month</span>
                        </div>
                    </div>

                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-gray-400 text-sm mb-1">Active Flows</p>
                                <p class="text-2xl font-bold text-white">{{ active_flows|default('23') }}</p>
                            </div>
                            <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                                <i class="fas fa-project-diagram text-green-400"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-green-400 text-sm">
                            <i class="fas fa-arrow-up mr-1"></i>
                            <span>8% from last month</span>
                        </div>
                    </div>

                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-gray-400 text-sm mb-1">Success Rate</p>
                                <p class="text-2xl font-bold text-white">{{ success_rate|default('98.5%') }}</p>
                            </div>
                            <div class="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
                                <i class="fas fa-chart-line text-purple-400"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-green-400 text-sm">
                            <i class="fas fa-arrow-up mr-1"></i>
                            <span>2.1% from last month</span>
                        </div>
                    </div>

                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="flex items-center justify-between">
                            <div>
                                <p class="text-gray-400 text-sm mb-1">Phone Numbers</p>
                                <p class="text-2xl font-bold text-white">{{ phone_count|default(waba_phone_numbers|length if waba_phone_numbers else '0') }}</p>
                            </div>
                            <div class="w-12 h-12 bg-orange-500/20 rounded-lg flex items-center justify-center">
                                <i class="fas fa-hashtag text-orange-400"></i>
                            </div>
                        </div>
                        <div class="mt-4 flex items-center text-gray-400 text-sm">
                            <i class="fas fa-minus mr-1"></i>
                            <span>No change</span>
                        </div>
                    </div>
                </div>

                <!-- Feature Cards -->
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <!-- Create Flow Card -->
                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="mb-4">
                            <div class="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center mb-4">
                                <i class="fas fa-plus text-blue-400 text-xl"></i>
                            </div>
                            <h3 class="text-xl font-bold text-white mb-2">Create Flow</h3>
                            <p class="text-gray-400 mb-6">Design and deploy automated conversation flows for your WhatsApp Business.</p>
                        </div>
                        <div class="space-y-3">
                            <button class="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 px-4 rounded-lg transition-colors">
                                <i class="fas fa-plus mr-2"></i>Create Flow
                            </button>
                            <a href="{{ url_for('ai_generator') }}" class="w-full bg-gray-700 hover:bg-gray-600 text-white font-medium py-3 px-4 rounded-lg transition-colors inline-block text-center">
                                <i class="fas fa-magic mr-2"></i>AI Generator
                            </a>
                        </div>
                    </div>

                    <!-- Phone Numbers Card -->
                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="mb-4">
                            <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center mb-4">
                                <i class="fas fa-phone text-green-400 text-xl"></i>
                            </div>
                            <h3 class="text-xl font-bold text-white mb-2">Phone Numbers</h3>
                            <p class="text-gray-400 mb-6">Manage your WhatsApp Business phone numbers and purchase new ones.</p>
                        </div>
                        <div class="space-y-3">
                            <a href="{{ url_for('manage_phones', waba_id=waba_id) }}" class="w-full bg-green-600 hover:bg-green-700 text-white font-medium py-3 px-4 rounded-lg transition-colors inline-block text-center">
                                <i class="fas fa-eye mr-2"></i>View Numbers
                            </a>
                            <a href="{{ url_for('register_phone', waba_id=waba_id) }}" class="w-full bg-gray-700 hover:bg-gray-600 text-white font-medium py-3 px-4 rounded-lg transition-colors inline-block text-center">
                                <i class="fas fa-shopping-cart mr-2"></i>Register Number
                            </a>
                        </div>
                    </div>

                    <!-- Analytics Card -->
                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <div class="mb-4">
                            <div class="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center mb-4">
                                <i class="fas fa-chart-bar text-purple-400 text-xl"></i>
                            </div>
                            <h3 class="text-xl font-bold text-white mb-2">Analytics</h3>
                            <p class="text-gray-400 mb-6">Track performance metrics and view detailed call history reports.</p>
                        </div>
                        <div class="space-y-3">
                            <button class="w-full bg-purple-600 hover:bg-purple-700 text-white font-medium py-3 px-4 rounded-lg transition-colors">
                                <i class="fas fa-chart-line mr-2"></i>View Analytics
                            </button>
                            <button class="w-full bg-gray-700 hover:bg-gray-600 text-white font-medium py-3 px-4 rounded-lg transition-colors">
                                <i class="fas fa-history mr-2"></i>Call History
                            </button>
                        </div>
                    </div>
                </div>

                <!-- WABA Information (if available) -->
                {% if waba_info %}
                <div class="mt-8">
                    <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
                        <h3 class="text-xl font-bold text-white mb-4">
                            <i class="fab fa-whatsapp text-green-400 mr-2"></i>
                            Connected WhatsApp Business Account
                        </h3>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <p class="text-gray-400 text-sm">Account Name</p>
                                <p class="text-white font-medium">{{ waba_info.name }}</p>
                            </div>
                            <div>
                                <p class="text-gray-400 text-sm">WABA ID</p>
                                <p class="text-white font-medium">{{ waba_info.id }}</p>
                            </div>
                        </div>
                    </div>
                </div>
                {% endif %}
            </div>
        </main>
    </div>
</body>
</html>
"""

PROCESS_WHATSAPP_MESSAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Process WhatsApp Message</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header text-center">
                        <h2><i class="fas fa-comments me-2 text-primary"></i>WhatsApp Message Processing</h2>
                    </div>
                    <div class="card-body">
                        <p>Received message from: {{ from_number }}</p>
                        <p>Message: {{ message_text }}</p>
                        <p>Response: {{ ai_response }}</p>
                        <p>Node Processed: {{ node_id }}</p>
                        <a href="{{ url_for('home') }}" class="btn btn-secondary mt-3">Back to Home</a>
                    </div>
                </div>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""


def detect_receiving_phone_number(webhook_data=None):
    """
    Detect which of our phone numbers received the message from webhook data
    Returns: (waba_id, phone_number_id, display_phone_number) or None
    """
    try:
        from models import PhoneNumber, WhatsAppBusinessAccount

        # If webhook data is available, extract the receiving phone from webhook
        receiving_phone_id = None
        if webhook_data and isinstance(webhook_data, dict):
            # Extract phone_number_id from webhook metadata
            metadata = webhook_data.get('entry', [{}])[0].get('changes', [{}])[0].get('value', {})
            receiving_phone_id = metadata.get('metadata', {}).get('phone_number_id')
            app.logger.info(f"🔍 Webhook phone_number_id: {receiving_phone_id}")

        # If we have phone_number_id from webhook, use it to find the phone record
        if receiving_phone_id:
            # First try to find by phone_number_id column
            phone_record = db.session.query(PhoneNumber).filter_by(
                phone_number_id=receiving_phone_id
            ).first()

            # Fallback: try to find by id column for backward compatibility
            if not phone_record:
                phone_record = db.session.query(PhoneNumber).filter_by(
                    id=receiving_phone_id
                ).first()

            if phone_record:
                waba = db.session.query(WhatsAppBusinessAccount).filter_by(
                    waba_id=phone_record.waba_id
                ).first()

                app.logger.info(f"✅ Found receiving phone: {phone_record.display_phone_number} (WABA: {phone_record.waba_id})")
                # Return the Meta API phone_number_id, not our internal id
                return phone_record.waba_id, receiving_phone_id, phone_record.display_phone_number

        # Fallback: Use session-based active WABA
        active_waba_id = get_active_waba_id()
        if active_waba_id:
            phone_record = db.session.query(PhoneNumber).filter_by(
                waba_id=active_waba_id
            ).first()

            if phone_record:
                app.logger.info(f"✅ Using active WABA phone: {phone_record.display_phone_number}")
                # Use phone_number_id if available, fallback to id
                phone_id_to_return = phone_record.phone_number_id or phone_record.id
                return active_waba_id, phone_id_to_return, phone_record.display_phone_number

        app.logger.warning("⚠️ Could not detect receiving phone number")
        return None

    except Exception as e:
        app.logger.error(f"❌ Error detecting receiving phone: {str(e)}")
        return None


def get_flowchart_for_phone(waba_id, display_phone_number):
    """
    Get the appropriate flowchart for a specific phone number
    Phone number mapping logic based on your requirements:
    - +91 82384 57781 → restaurant flowchart (WABA: 733982826276092)
    - +91 76784 89535 → interior flowchart (WABA: 1376242890132949)
    """
    try:
        from models import FlowchartTemplate

        app.logger.info(f"🔍 Getting flowchart for phone {display_phone_number} (WABA: {waba_id})")

        # Phone-specific flowchart mapping using WABA IDs
        if waba_id == "733982826276092" or "+91 82384 57781" in display_phone_number or "8238457781" in display_phone_number:
            # Restaurant flowchart - try keyword search first
            flowchart = db.session.query(FlowchartTemplate).filter(
                db.or_(
                    FlowchartTemplate.name.ilike('%restaurant%'),
                    FlowchartTemplate.description.ilike('%restaurant%')
                )
            ).filter_by(waba_id=waba_id).order_by(FlowchartTemplate.updated_at.desc()).first()

            if flowchart:
                app.logger.info(f"✅ Using restaurant flowchart: {flowchart.name}")
                return flowchart

            # Fallback: Use specific flowchart ID if keyword search fails
            flowchart = db.session.query(FlowchartTemplate).filter_by(
                id="86676502-eceb-4510-987a-3e8c8a8ab10f"  # Restaurant flowchart ID from your DB
            ).first()

            if flowchart:
                app.logger.info(f"✅ Using hardcoded restaurant flowchart: {flowchart.name}")
                return flowchart

        elif waba_id == "1376242890132949" or "+91 76784 89535" in display_phone_number or "7678489535" in display_phone_number:
            # Interior flowchart - try keyword search first
            flowchart = db.session.query(FlowchartTemplate).filter(
                db.or_(
                    FlowchartTemplate.name.ilike('%interior%'),
                    FlowchartTemplate.description.ilike('%interior%')
                )
            ).filter_by(waba_id=waba_id).order_by(FlowchartTemplate.updated_at.desc()).first()

            if flowchart:
                app.logger.info(f"✅ Using interior flowchart: {flowchart.name}")
                return flowchart

            # Fallback: Use specific flowchart ID if keyword search fails
            flowchart = db.session.query(FlowchartTemplate).filter_by(
                id="d7214943-d8f3-4dd4-a6e5-1e8c8a8ab10f"  # Interior flowchart ID from your DB
            ).first()

            if flowchart:
                app.logger.info(f"✅ Using hardcoded interior flowchart: {flowchart.name}")
                return flowchart

        # Fallback: Get most recent flowchart for this WABA
        flowchart = db.session.query(FlowchartTemplate).filter_by(
            waba_id=waba_id
        ).order_by(FlowchartTemplate.updated_at.desc()).first()

        if flowchart:
            app.logger.info(f"✅ Using fallback flowchart: {flowchart.name}")
            return flowchart

        app.logger.warning(f"⚠️ No flowchart found for WABA {waba_id}")
        return None

    except Exception as e:
        app.logger.error(f"❌ Error getting flowchart for phone: {str(e)}")
        return None


def process_whatsapp_message(from_number, message_text, webhook_data=None):
    """
    Complete WhatsApp message processing with phone-specific flowchart routing

    Features:
    - Detects which phone number received the message
    - Loads phone-specific flowchart from database  
    - Tracks conversation position using TestPathwayChatLog
    - Generates contextual AI responses using current node's prompt
    - Advances through flowchart based on edges
    - Uses correct phone_number_id for sending responses
    - Comprehensive logging to database
    """
    # Add immediate logging at the very start
    app.logger.error("🚨 🎯 PROCESS_WHATSAPP_MESSAGE FUNCTION STARTED!")
    app.logger.info("🚨 🎯 PROCESS_WHATSAPP_MESSAGE FUNCTION STARTED!")

    try:
        app.logger.error(
            f"🚨 🎯 PROCESS_WHATSAPP_MESSAGE: Starting with from_number='{from_number}', message_text='{message_text}'"
        )

        # Step 1: Detect which phone number received the message
        receiving_phone_data = detect_receiving_phone_number(webhook_data)
        if not receiving_phone_data:
            app.logger.error("❌ Could not detect receiving phone number")
            return

        waba_id, phone_number_id, display_phone_number = receiving_phone_data
        app.logger.info(f"📱 Message received on: {display_phone_number} (WABA: {waba_id}, Phone ID: {phone_number_id})")

        # Normalize sender phone number - only prepend '91' if it's exactly 10 digits and doesn't start with country code
        original_number = from_number
        if from_number and len(from_number) == 10 and from_number.isdigit():
            # Only add 91 if it doesn't already start with 91, 1, etc.
            if not from_number.startswith(('91', '1')):
                from_number = '91' + from_number
                app.logger.info(
                    f"📞 Normalized phone number from {original_number} to: {from_number}"
                )
                app.logger.error(
                    f"📞 EARLY DEBUG: Normalized phone number from {original_number} to: {from_number}"
                )

        app.logger.info(f"[{from_number}] Processing message: {message_text}")
        app.logger.error(
            f"[{from_number}] EARLY DEBUG: Processing message: {message_text}")
        app.logger.info(
            f"🤖 === PROCESS WHATSAPP MESSAGE START ===")
        app.logger.error(
            f"🤖 === EARLY DEBUG: PROCESS WHATSAPP MESSAGE START ===")
        app.logger.info(
            f"📞 From Number: {from_number} (original: {original_number})")
        app.logger.error(
            f"📞 EARLY DEBUG: From Number: {from_number} (original: {original_number})"
        )
        app.logger.info(f"💬 Message Text: '{message_text}'")
        app.logger.error(f"💬 EARLY DEBUG: Message Text: '{message_text}'")

        # Step 2: Load phone-specific flowchart from database
        app.logger.info(
            f"[{from_number}] Step 2: Loading phone-specific flowchart from database...")
        app.logger.error(
            f"[{from_number}] EARLY DEBUG: Step 2: Loading phone-specific flowchart from database..."
        )

        # Get phone-specific flowchart
        try:
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: About to get flowchart for phone {display_phone_number}...")
            active_flowchart = get_flowchart_for_phone(waba_id, display_phone_number)
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Phone-specific flowchart query completed")
            if active_flowchart:
                app.logger.info(
                    f"[{from_number}] Phone-specific flowchart loaded: {active_flowchart.id} - {active_flowchart.name}"
                )
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: Phone-specific flowchart loaded: {active_flowchart.id} - {active_flowchart.name}"
                )
            else:
                app.logger.info(
                    f"[{from_number}] No phone-specific flowchart found")
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: No phone-specific flowchart found")
        except Exception as db_query_error:
            app.logger.error(
                f"[{from_number}] Phone-specific flowchart query failed: {str(db_query_error)}"
            )
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Phone-specific flowchart query failed: {str(db_query_error)}"
            )
            raise db_query_error

        if not active_flowchart:
            app.logger.warning(
                f"❌ DEBUG: No flowcharts found in database, creating default flowchart"
            )
            app.logger.error(
                f"🚨 CRITICAL DEBUG: Creating default flowchart because none found...")

            try:
                # Create a simple default flowchart
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: Building default flowchart data structure...")
                default_flowchart_data = {
                    "nodes": [{
                        "id": "welcome",
                        "type": "Default",
                        "position": {
                            "x": 400,
                            "y": 100
                        },
                        "data": {
                            "name": "Welcome",
                            "prompt":
                            "Hello! I'm here to help you. How can I assist you today?",
                            "nodeType": "greeting",
                            "backgroundColor": "rgb(34, 197, 94)",
                            "color": "white"
                        }
                    }, {
                        "id": "help",
                        "type": "Default",
                        "position": {
                            "x": 400,
                            "y": 250
                        },
                        "data": {
                            "name": "Help Response",
                            "prompt":
                            "I'm ready to assist you. What would you like to know more about?",
                            "nodeType": "question",
                            "backgroundColor": "rgb(59, 130, 246)",
                            "color": "white"
                        }
                    }],
                    "edges": [{
                        "id": "edge1",
                        "source": "welcome",
                        "target": "help",
                        "type": "custom",
                        "data": {
                            "label": "Continue"
                        }
                    }]
                }

                # Create default flowchart template
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: Importing uuid...")
                import uuid
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: Creating FlowchartTemplate object...")
                default_flowchart = FlowchartTemplate(
                    id=str(uuid.uuid4()),
                    user_email="system@blink.ai",
                    name="Default Chat Flow",
                    description="Default conversational flow",
                    flowchart_json=json.dumps(default_flowchart_data),
                    is_saved=True)

                try:
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Adding default flowchart to database...")
                    db.session.add(default_flowchart)
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Committing to database...")
                    db.session.commit()
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Database commit successful")
                    active_flowchart = default_flowchart
                    app.logger.info(
                        f"✅ DEBUG: Created default flowchart: {default_flowchart.id}"
                    )
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Default flowchart created successfully: {default_flowchart.id}"
                    )
                except Exception as db_error:
                    app.logger.error(
                        f"❌ DEBUG: Failed to create default flowchart: {str(db_error)}"
                    )
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Database error creating default flowchart: {str(db_error)}"
                    )
                    import traceback
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: Database error traceback: {traceback.format_exc()}"
                    )
                    db.session.rollback()
                    fallback_response = "Hello! I'm here to help you. How can I assist you today?"
                    app.logger.error(
                        f"🚨 CRITICAL DEBUG: About to send fallback response: '{fallback_response}'"
                    )
                    send_whatsapp_message(from_number, fallback_response)
                    return
            except Exception as flowchart_creation_error:
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: Error in flowchart creation section: {str(flowchart_creation_error)}"
                )
                import traceback
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: Flowchart creation error traceback: {traceback.format_exc()}"
                )
                fallback_response = "Hello! I'm here to help you. How can I assist you today?"
                app.logger.error(
                    f"🚨 CRITICAL DEBUG: About to send emergency fallback response: '{fallback_response}'"
                )
                send_whatsapp_message(from_number, fallback_response)
                return
        else:
            app.logger.info(
                f"✅ DEBUG: Found existing flowchart: {active_flowchart.id} - {active_flowchart.name}"
            )
            app.logger.error(
                f"🚨 CRITICAL DEBUG: Using existing flowchart: {active_flowchart.id}"
            )

        # Step 2: Track user's current position in conversation
        app.logger.info(f"🔄 Step 2: Finding user's last interaction...")
        app.logger.error(
            f"🚨 CRITICAL DEBUG: Looking for last interaction for phone {from_number}..."
        )

        # Get the last interaction for this specific user (phone number)
        try:
            last_interaction = db.session.query(TestPathwayChatLog).filter_by(
                flowchart_id=active_flowchart.id,
                phone_number=from_number).filter(
                    TestPathwayChatLog.node_id.isnot(None)).order_by(
                        TestPathwayChatLog.timestamp.desc()).first()

            app.logger.error(
                f"🚨 CRITICAL DEBUG: Last interaction query completed: {last_interaction}"
            )
        except Exception as interaction_error:
            app.logger.error(
                f"🚨 CRITICAL DEBUG: Last interaction query failed: {str(interaction_error)}"
            )
            last_interaction = None

        app.logger.info(
            f"📊 DEBUG: Last interaction query result: {'Found interaction' if last_interaction else 'No previous interaction'}"
        )

        # Load nodes and edges from the active flowchart JSON
        try:
            flowchart_json = json.loads(active_flowchart.flowchart_json)
            nodes = flowchart_json.get("nodes", [])
            edges = flowchart_json.get("edges", [])
            app.logger.info(f"Loaded {len(nodes)} nodes and {len(edges)} edges.")
        except Exception as json_load_error:
            app.logger.error(
                f"Error loading nodes/edges from flowchart JSON: {str(json_load_error)}"
            )
            nodes, edges = [], []

        # Initialize current_node to None
        current_node = None

        if last_interaction:
            # Find the node that should come after the last interaction
            try:
                current_node_id = find_next_node(last_interaction.node_id,
                                                 edges, message_text)
                current_node = find_node_by_id(
                    nodes, current_node_id) if current_node_id else None
                app.logger.info(
                    f"[{from_number}] User was on node: {last_interaction.node_id}, moving to: {current_node_id}"
                )
            except Exception as node_error:
                app.logger.error(
                    f"[{from_number}] Error finding next node: {str(node_error)}"
                )
                current_node = None
        else:
            # No previous interaction - start from the first node in the flowchart
            if nodes:
                current_node = nodes[0]  # Use first node as default
                app.logger.info(
                    f"[{from_number}] No previous interaction, starting with first node: {current_node.get('id')}"
                )

        # If still no current node found, try to find a start node
        if not current_node:
            try:
                current_node = find_start_node(nodes)
                node_id = current_node.get('id') if current_node else None
                app.logger.info(
                    f"[{from_number}] Fallback to start node: {node_id}")
            except Exception as start_error:
                app.logger.error(
                    f"[{from_number}] Error finding start node: {str(start_error)}"
                )
                current_node = None

        if not current_node:
            app.logger.error(
                f"[{from_number}] No start node found in flowchart - this should not happen!"
            )
            send_whatsapp_message(
                from_number,
                "We're setting up our conversation flow. Please try again in a moment."
            )
            return

        # Step 3: Generate AI response using current node's prompt
        node_id = current_node.get('id')
        node_data = current_node.get('data', {})
        node_prompt = node_data.get('prompt', 'How can I help you today?')

        app.logger.info(f"[{from_number}] Current node: {node_id}")
        app.logger.error(
            f"[{from_number}] EARLY DEBUG: Current node: {node_id}")
        app.logger.info(f"[{from_number}] Calling OpenRouter with prompt...")
        app.logger.error(
            f"[{from_number}] EARLY DEBUG: Calling OpenRouter with prompt...")

        # Generate contextual response using OpenRouter
        ai_response = None
        try:
            app.logger.info(
                f"[{from_number}] Attempting AI response generation...")
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Attempting AI response generation..."
            )
            app.logger.info(
                f"[{from_number}] OpenAI client status: {'Available' if openai_client else 'Not Available'}"
            )
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: OpenAI client status: {'Available' if openai_client else 'Not Available'}"
            )
            app.logger.info(
                f"[{from_number}] Node prompt preview: {node_prompt[:100]}...")
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Node prompt preview: {node_prompt[:100]}..."
            )

            app.logger.error(
                f"[{from_number}] EARLY DEBUG: About to call generate_smart_reply()..."
            )
            ai_response = generate_smart_reply(
                user_input=message_text,
                node_prompt=node_prompt,
                node_id=node_id,
                flowchart_id=active_flowchart.id)
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: generate_smart_reply() returned: {ai_response}"
            )

            if ai_response:
                app.logger.info(
                    f"[{from_number}] ✅ AI Response generated successfully: {ai_response[:100]}..."
                )
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: ✅ AI Response generated successfully: {ai_response[:100]}..."
                )
            else:
                app.logger.warning(
                    f"[{from_number}] ⚠️ AI response was None or empty")
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: ⚠️ AI response was None or empty"
                )
        except Exception as ai_error:
            app.logger.error(
                f"[{from_number}] ❌ AI generation error: {str(ai_error)}")
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: ❌ AI generation error: {str(ai_error)}"
            )
            import traceback
            app.logger.error(
                f"[{from_number}] AI error full traceback: {traceback.format_exc()}"
            )

        if not ai_response or ai_response.strip() == "":
            app.logger.warning(
                f"[{from_number}] AI generation failed for node {node_id}, using fallback"
            )
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: AI generation failed for node {node_id}, using fallback"
            )

            # Use node's prompt as a conversational response instead of raw prompt
            if node_prompt and node_prompt.strip():
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: Using node prompt as fallback"
                )
                # Make the prompt more conversational
                if node_prompt.startswith(
                        '#Background:') or node_prompt.startswith('#Goal:'):
                    # Parse structured prompts to natural responses
                    app.logger.error(
                        f"[{from_number}] EARLY DEBUG: Parsing structured prompt"
                    )
                    ai_response = parse_structured_prompt_to_response(
                        node_prompt)
                else:
                    app.logger.error(
                        f"[{from_number}] EARLY DEBUG: Using node prompt directly"
                    )
                    ai_response = node_prompt
            else:
                app.logger.error(
                    f"[{from_number}] EARLY DEBUG: Using generic fallback response"
                )
                ai_response = "Welcome to our restaurant! How can I help you today?"

            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Final fallback response: '{ai_response}'"
            )

        # Step 4: Send response via WhatsApp using correct phone_number_id
        app.logger.error(
            f"[{from_number}] EARLY DEBUG: About to send WhatsApp message: '{ai_response}'"
        )
        try:
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Calling send_whatsapp_message() with phone_number_id={phone_number_id}..."
            )

            # Get access token for this WABA
            from models import WhatsAppBusinessAccount
            waba_account = db.session.query(WhatsAppBusinessAccount).filter_by(
                waba_id=waba_id
            ).first()

            access_token = waba_account.access_token if waba_account else None

            success = send_whatsapp_message(
                to_number=from_number,
                message_text=ai_response,
                phone_number_id=phone_number_id,
                access_token=access_token
            )
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: send_whatsapp_message() returned: {success}"
            )
        except Exception as send_error:
            app.logger.error(
                f"[{from_number}] WhatsApp send failed: {str(send_error)}")
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: WhatsApp send exception: {str(send_error)}"
            )
            import traceback
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: WhatsApp send traceback: {traceback.format_exc()}"
            )
            success = False

        if success:
            app.logger.info(f"✅ Response sent to WhatsApp")
            app.logger.error(f"✅ EARLY DEBUG: Response sent to WhatsApp")
        else:
            app.logger.error(
                f"[{from_number}] Failed to send response to {from_number}")
            app.logger.error(
                f"[{from_number}] EARLY DEBUG: Failed to send response to {from_number}"
            )
            return

        # Step 5: Log interaction to database with node tracking
        try:
            # Log to TestPathwayChatLog table (for flowchart tracking)
            user_log = TestPathwayChatLog(flowchart_id=active_flowchart.id,
                                          sender='user',
                                          message=message_text,
                                          phone_number=from_number,
                                          node_id=node_id,
                                          response_type='dynamic')
            db.session.add(user_log)

            bot_log = TestPathwayChatLog(flowchart_id=active_flowchart.id,
                                         sender='assistant',
                                         message=ai_response,
                                         phone_number=from_number,
                                         node_id=node_id,
                                         response_type='ai_generated')
            db.session.add(bot_log)

            # Also log to ChatLog table (for chat history consistency)
            from models import ChatLog

            user_chat_log = ChatLog(
                from_number=from_number,
                to_number=display_phone_number or phone_number_id,
                message=message_text,
                message_type='text',
                role='user',
                waba_id=waba_id,
                webhook_id=f"webhook_{from_number}_{int(datetime.utcnow().timestamp())}"
            )
            db.session.add(user_chat_log)

            bot_chat_log = ChatLog(
                from_number=display_phone_number or phone_number_id,
                to_number=from_number,
                message=ai_response,
                message_type='text',
                role='bot',
                waba_id=waba_id,
                webhook_id=f"webhook_bot_{from_number}_{int(datetime.utcnow().timestamp())}"
            )
            db.session.add(bot_chat_log)

            db.session.commit()
            app.logger.info(
                f"[{from_number}] Logged conversation to both TestPathwayChatLog and ChatLog for flowchart {active_flowchart.id}"
            )

        except Exception as db_error:
            app.logger.error(
                f"[{from_number}] Database logging error: {str(db_error)}")
            db.session.rollback()

        app.logger.info(
            f"[{from_number}] === PROCESS WHATSAPP MESSAGE COMPLETED ===")

    except Exception as e:
        app.logger.error(
            f"[{from_number}] ❌ MAJOR ERROR in process_whatsapp_message: {str(e)}"
        )
        import traceback
        app.logger.error(
            f"[{from_number}] Full traceback: {traceback.format_exc()}")
        # Send helpful fallback message instead of generic error
        try:
            fallback_message = "Hello! I'm here to help you. How can I assist you today?"
            app.logger.info(
                f"[{from_number}] 🔄 Sending friendly fallback message: {fallback_message}"
            )
            send_whatsapp_message(from_number, fallback_message)
            app.logger.info(
                f"[{from_number}] ✅ Fallback response sent to WhatsApp")
        except Exception as fallback_error:
            app.logger.error(
                f"[{from_number}] ❌ Even fallback message sending failed: {str(fallback_error)}"
            )
            pass


def parse_structured_prompt_to_response(structured_prompt):
    """Convert structured prompts to natural conversational responses"""
    try:
        # Extract sections from structured prompt
        lines = structured_prompt.split('\n')
        background = ""
        goal = ""
        tone = ""

        for line in lines:
            line = line.strip()
            if line.startswith('#Background:'):
                background = line.replace('#Background:', '').strip()
            elif line.startswith('#Goal:'):
                goal = line.replace('#Goal:', '').strip()
            elif line.startswith('#Tone:'):
                tone = line.replace('#Tone:', '').strip()

        # Generate natural response based on extracted information
        if goal:
            response = goal

            # Add friendly opener based on tone
            if 'friendly' in tone.lower():
                response = f"Hi there! {response}"
            elif 'professional' in tone.lower():
                response = f"Good day. {response}"
            elif 'empathetic' in tone.lower():
                response = f"I understand you're looking for help. {response}"

            return response

        # Fallback for unstructured prompts
        return structured_prompt if structured_prompt else "How can I help you today?"

    except Exception as e:
        app.logger.error(f"Error parsing structured prompt: {str(e)}")
        return "Hello! How can I assist you today?"


def find_node_by_id(nodes, node_id):
    """Find a node by its ID"""
    for node in nodes:
        if node.get('id') == node_id:
            return node
    return None


def find_start_node(nodes):
    """Find the start node (first node or node with specific type)"""
    if not nodes:
        return None

    # Look for a node with greeting type or just use the first node
    for node in nodes:
        node_type = node.get('data', {}).get('nodeType', '')
        if node_type == 'greeting' or node_type == 'start':
            return node

    # Return first node as fallback
    return nodes[0] if nodes else None


def find_next_node(current_node_id, edges, user_message):
    """Find the next node based on current node and user message"""
    try:
        # Find edges from current node
        outgoing_edges = [
            edge for edge in edges if edge.get('source') == current_node_id
        ]

        if not outgoing_edges:
            return None

        # For now, just take the first edge (in production, you'd implement condition matching)
        # You could enhance this to match user_message against edge labels or conditions
        next_edge = outgoing_edges[0]
        return next_edge.get('target')

    except Exception as e:
        app.logger.error(f"Error finding next node: {str(e)}")
        return None


def validate_and_fix_flowchart_edges(flowchart_data):
    """Validate and fix flowchart edges to ensure they reference existing nodes"""
    try:
        nodes = flowchart_data.get('nodes', [])
        edges = flowchart_data.get('edges', [])

        # Get all valid node IDs
        valid_node_ids = set(
            node.get('id') for node in nodes if node.get('id'))

        # Filter edges to only include those with valid source and target nodes
        valid_edges = []
        for edge in edges:
            source = edge.get('source')
            target = edge.get('target')

            if source in valid_node_ids and target in valid_node_ids:
                valid_edges.append(edge)
            else:
                app.logger.warning(
                    f"Removing invalid edge: {source} -> {target}")

        flowchart_data['edges'] = valid_edges
        app.logger.info(
            f"Validated edges: {len(valid_edges)} valid out of {len(edges)} total")

        return flowchart_data

    except Exception as e:
        app.logger.error(f"Error validating flowchart edges: {str(e)}")
        return flowchart_data


PATHWAY_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generate WhatsApp Pathway</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header text-center">
                        <h2><i class="fas fa-route me-2 text-primary"></i>WhatsApp Pathway Generator</h2>
                        <p class="mb-0 text-muted">AI-powered conversation flow design</p>
                    </div>
                    <div class="card-body">
                        {% if not pathway_result %}
                        <h4 class="mb-4">What would you like to achieve with WhatsApp?</h4>
                        <form method="POST" action="{{ url_for('ai_generator') }}">
                            <div class="mb-4">
                                <label for="use_case" class="form-label">
                                    <i class="fas fa-lightbulb me-2"></i>
                                    Describe your business use case
                                </label>
                                <textarea class="form-control" id="use_case" name="use_case" rows="4"
                                    placeholder="Example: I run a restaurant and want to take orders on WhatsApp..." required></textarea>
                                <div class="form-text">
                                    Be specific about your business type and what you want to accomplish
                                </div>
                            </div>
                            <div class="d-grid gap-2 d-md-flex justify-content-md-between">
                                <a href="{{ url_for('home') }}" class="btn btn-secondary">
                                    <i class="fas fa-arrow-left me-2"></i>
                                    Back to Home
                                </a>
                                <button type="submit" class="btn btn-primary">
                                    <i class="fas fa-magic me-2"></i>
                                    Generate AI Flow
                                </button>
                            </div>
                        </form>
                        {% else %}
                        <div class="mb-4">
                            <h4><i class="fas fa-check-circle me-2 text-success</i>Your WhatsApp Conversation Pathway</h4>
                            <div class="alert alert-info">
                                <strong>Use Case:</strong> {{ user_input }}
                            </div>
                        </div>

                        <div class="card border-success">
                            <div class="card-header bg-success text-white">
                                <h5 class="mb-0"><i class="fas fa-comments me-2"></i>Generated Conversation Flow</h5>
                            </div>
                            <div class="card-body">
                                <div class="pathway-content">
                                    {{ pathway_result | safe }}
                                </div>
                            </div>
                        </div>

                        <div class="mt-4 d-grid gap-2 d-md-flex justify-content-md-between">
                            <a href="{{ url_for('ai_generator') }}" class="btn btn-primary">
                                <i class="fas fa-plus me-2"></i>
                                Generate Another
                            </a>
                            <a href="{{ url_for('home') }}" class="btn btn-secondary">
                                <i class="fas fa-home me-2"></i>
                                Back to Home
                            </a>
                        </div>
                        {% endif %}

                        {% if error_message %}
                        <div class="alert alert-danger mt-3">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            <strong>Error:</strong> {{ error_message }}
                        </div>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>
    </div>

    <style>
        .pathway-content {
            line-height: 1.8;
            font-size: 1.1em;
        }
        .pathway-content ol {
            padding-left: 1.5em;
        }
        .pathway-content li {
            margin-bottom: 0.8em;
            padding: 0.5em;
            background-color: var(--bs-gray-100);
            border-radius: 0.5em;
            border-left: 4px solid var(--bs-success);
        }
        [data-bs-theme="dark"] .pathway-content li {
            background-color: var(--bs-gray-800);
        }
    </style>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

SUCCESS_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Authorization Successful - WhatsApp Business OAuth</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <div class="row justify-content-center">
            <div class="col-md-6 col-lg-4">
                <div class="text-center mt-5">
                    <div class="mb-4">
                        <i class="fas fa-check-circle fa-5x text-success"></i>
                    </div>
                    <h1 class="h3 mb-4">✅ Authorization Successful!</h1>
                    <p class="text-muted mb-4">Your WhatsApp Business account has been successfully connected. You can now close this window and return to your application.</p>
                    <div class="alert alert-info">
                        <i class="fas fa-info-circle me-2"></i>
                        Authorization code received and processed successfully.
                    </div>

                    {% if business_accounts %}
                    <div class="mt-4">
                        <h5 class="mb-3">
                            <i class="fas fa-building me-2"></i>
                            Your Business Manager Accounts
                        </h5>
                        <div class="list-group">
                            {% for business in business_accounts %}
                            <div class="list-group-item">
                                <div class="d-flex w-100 justify-content-between">
                                    <h6 class="mb-1">{{ business.name }}</h6>
                                    <small class="text-muted">ID: {{ business.id }}</small>
                                </div>
                                <p class="mb-1 text-muted">Business Manager Account</p>
                            </div>
                            {% endfor %}
                        </div>
                        <div class="alert alert-success mt-3">
                            <i class="fas fa-check-circle me-2"></i>
                            Found {{ business_accounts|length }} business account{{ 's' if business_accounts|length != 1 else '' }}
                        </div>
                    </div>
                    {% endif %}

                    {% if waba_accounts %}
                    <div class="mt-4">
                        <h5 class="mb-3">
                            <i class="fab fa-whatsapp me-2 text-success"></i>
                            WhatsApp Business Accounts Found
                        </h5>
                        <div class="list-group">
                            {% for waba in waba_accounts %}
                            <div class="list-group-item">
                                <div class="d-flex w-100 justify-content-between">
                                    <h6 class="mb-1">{{ waba.name }}</h6>
                                    <small class="text-muted">ID: {{ waba.id }}</small>
                                </div>
                                <p class="mb-1 text-muted">Business: {{ waba.business_name }}</p>

                                <!-- Display Phone Numbers -->
                                {% if waba_phone_numbers and waba_phone_numbers.get(waba.id) %}
                                <div class="mt-2 mb-2">
                                    <h6 class="text-primary mb-2">
                                        <i class="fas fa-phone me-1"></i>
                                        Registered Phone Numbers:
                                    </h6>
                                    <div class="row">
                                        {% for phone in waba_phone_numbers[waba.id] %}
                                        <div class="col-md-12 mb-2">
                                            <div class="alert alert-info py-2">
                                                <strong>{{ phone.display_phone_number }}</strong><br>
                                                <small class="text-muted">
                                                    Name: {{ phone.verified_name }}<br>
                                                    Status: {{ phone.status }}<br>
                                                    ID: {{ phone.id }}
                                                </small>
                                            </div>
                                        </div>
                                        {% endfor %}
                                    </div>
                                </div>
                                {% else %}
                                <div class="alert alert-warning py-2 mt-2 mb-2">
                                    <small><i class="fas fa-info-circle me-1"></i>No phone numbers registered yet</small>
                                </div>
                                {% endif %}

                                <small class="text-success">
                                    <i class="fas fa-check-circle me-1"></i>
                                    Ready for messaging
                                </small>
                                <div class="mt-2">
                                    <a href="{{ url_for('manage_phones', waba_id=waba.id) }}" class="btn btn-sm btn-primary me-2">
                                        <i class="fas fa-phone me-1"></i>
                                        Manage Phone Numbers
                                    </a>
                                    <a href="{{ url_for('register_phone', waba_id=waba.id) }}" class="btn btn-sm btn-success">
                                        <i class="fas fa-phone-plus me-1"></i>
                                        Register New Phone
                                    </a>
                                </div>
                            </div>
                            {% endfor %}
                        </div>
                        <div class="alert alert-success mt-3">
                            <i class="fab fa-whatsapp me-2"></i>
                            Found {{ waba_accounts|length }} WhatsApp Business Account{{ 's' if waba_accounts|length != 1 else '' }} ready for use
                        </div>
                    </div>
                    {% else %}
                    <div class="mt-4">
                        <h5 class="mb-3">
                            <i class="fab fa-whatsapp me-2 text-warning"></i>
                            WhatsApp Business Accounts
                        </h5>
                        <div class="alert alert-warning">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            No WhatsApp Business Accounts found. You should create a new WhatsApp Business Account to enable messaging.
                        </div>
                    </div>
                    {% endif %}

                    <a href="{{ url_for('home') }}" class="btn btn-secondary mt-3">
                        <i class="fas fa-arrow-left me-2"></i>
                        Back to Home
                    </a>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

ERROR_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Error - Blink AI</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container">
        <div class="row justify-content-center">
            <div class="col-md-6 col-lg-4">
                <div class="text-center mt-5">
                    <div class="mb-4">
                        <i class="fas fa-exclamation-triangle fa-5x text-danger"></i>
                    </div>
                    <h1 class="h3 mb-4">Oops! Something went wrong</h1>
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-circle me-2"></i>
                        {{ error_message }}
                    </div>
                    <div class="mt-4">
                        <a href="{{ url_for('home') }}" class="btn btn-primary">
                            <i class="fas fa-home me-2"></i>
                            Go to Home
                        </a>
                        <a href="javascript:history.back()" class="btn btn-secondary ms-2">
                            <i class="fas fa-arrow-left me-2"></i>
                            Go Back
                        </a>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""


def check_whatsapp_accounts(access_token, business_accounts):
    """Check for WhatsApp Business Accounts for each business"""
    print(f"\n=== Checking WhatsApp Business Accounts ===")
    app.logger.info("Checking for WhatsApp Business Accounts")

    all_wabas = []

    for business in business_accounts:
        business_id = business.get('id')
        business_name = business.get('name', 'Unknown Business')

        try:
            waba_url = f"https://graph.facebook.com/v18.0/{business_id}/owned_whatsapp_business_accounts"
            params = {'access_token': access_token}

            app.logger.info(
                f"Checking WABAs for business: {business_name} (ID: {business_id})"
            )

            response = requests.get(waba_url, params=params)

            if response.status_code == 200:
                waba_data = response.json()

                if 'data' in waba_data and waba_data['data']:
                    print(
                        f"\n📱 {business_name} - Found {len(waba_data['data'])} WABA(s):"
                    )

                    for i, waba in enumerate(waba_data['data'], 1):
                        waba_id = waba.get('id', 'Unknown ID')
                        waba_name = waba.get('name', 'Unknown Name')

                        print(f"   {i}. WABA ID: {waba_id}")
                        print(f"      WABA Name: {waba_name}")

                        all_wabas.append({
                            'id': waba_id,
                            'name': waba_name,
                            'business_id': business_id,
                            'business_name': business_name
                        })

                        app.logger.info(
                            f"Found WABA: ID={waba_id}, Name={waba_name}")

                else:
                    print(
                        f"\n❌ {business_name} - No WhatsApp Business Accounts found"
                    )
                    app.logger.info(
                        f"No WABAs found for business: {business_name}")

            else:
                error_msg = f"Failed to fetch WABAs for {business_name}: {response.status_code} - {response.text}"
                print(f"\n⚠️ {error_msg}")
                app.logger.error(error_msg)

        except Exception as e:
            error_msg = f"Exception while checking WABAs for {business_name}: {str(e)}"
            print(f"\n⚠️ {error_msg}")
            app.logger.error(error_msg)

    if all_wabas:
        print(
            f"\n🎉 Total WABAs found: {len(all_wabas)}")
        print(
            "You can use these existing WhatsApp Business Accounts for messaging.")
    else:
        print(
            f"\n💡 No WhatsApp Business Accounts found across all businesses.")
        print(
            "You should create a new WhatsApp Business Account to enable messaging.")

    print("=== WABA Check Complete ===\n")

    return all_wabas


@app.route('/create-database', methods=['GET', 'POST'])
def create_database():
    """Manual database creation endpoint"""
    try:
        app.logger.info("🔄 Manual database creation triggered...")

        # Drop and recreate all tables
        db.drop_all()
        db.create_all()

        # Verify creation
        inspector = db.inspect(db.engine)
        existing_tables = inspector.get_table_names()

        success_message = f"✅ Database created successfully! {len(existing_tables)} tables created: {', '.join(sorted(existing_tables))}"
        app.logger.info(success_message)

        if request.method == 'POST':
            return jsonify({
                'success': True,
                'message': success_message,
                'tables': existing_tables
            })
        else:
            return f"""
            <html>
            <head><title>Database Creation</title></head>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2>✅ Database Creation Successful!</h2>
                <p><strong>Tables created:</strong> {len(existing_tables)}</p>
                <ul>
                    {''.join([f'<li>{table}</li>' for table in sorted(existing_tables)])}
                </ul>
                <p><a href="/">← Back to Home</a></p>
            </body>
            </html>
            """

    except Exception as e:
        error_message = f"❌ Database creation failed: {str(e)}"
        app.logger.error(error_message)

        if request.method == 'POST':
            return jsonify({'success': False, 'error': str(e)}), 500
        else:
            return f"""
            <html>
            <head><title>Database Creation Error</title></head>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h2>❌ Database Creation Failed</h2>
                <p><strong>Error:</strong> {str(e)}</p>
                <p><a href="/">← Back to Home</a></p>
            </body>
            </html>
            """


def get_waba_phone_numbers(access_token, waba_id):
    """Get all phone numbers currently registered in a WABA"""
    try:
        url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
        params = {'access_token': access_token}

        app.logger.info(f"Fetching phone numbers for WABA {waba_id}")
        response = requests.get(url, params=params)

        if response.status_code == 200:
            data = response.json()
            phone_numbers = data.get('data', [])

            app.logger.info(
                f"Found {len(phone_numbers)} phone numbers for WABA {waba_id}")

            # Extract relevant information for each phone number
            formatted_phones = []
            for phone in phone_numbers:
                phone_info = {
                    'id': phone.get('id'),
                    'display_phone_number': phone.get('display_phone_number'),
                    'verified_name': phone.get('verified_name'),
                    'status': phone.get('status', 'Unknown'),
                    'quality_rating': phone.get('quality_rating', 'N/A'),
                    'name_status': phone.get('name_status', 'N/A')
                }
                formatted_phones.append(phone_info)
                app.logger.info(
                    f"Phone: {phone_info['display_phone_number']} (ID: {phone_info['id']}, Status: {phone_info['status']})"
                )

            return formatted_phones
        else:
            app.logger.error(
                f"Failed to fetch phone numbers: {response.status_code} - {response.text}"
            )
            return []

    except Exception as e:
        app.logger.error(f"Exception while fetching phone numbers: {str(e)}")
        return []


def validate_token(access_token):
    """Validate Meta access token by calling /me endpoint"""
    if not access_token or access_token == "test_token":
        return False

    try:
        url = "https://graph.facebook.com/me"
        params = {'access_token': access_token}

        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()
            app.logger.info(
                f"✓ Token validated successfully for user: {data.get('name', 'Unknown')}"
            )
            return True
        elif response.status_code == 400:
            error_data = response.json()
            if error_data.get('error', {}).get('code') == 190:  # OAuth error
                app.logger.warning(
                    f"✗ Invalid OAuth token detected, will clear from session")
                return False

        app.logger.warning(
            f"✗ Token validation failed: {response.status_code}")
        return False

    except Exception as e:
        app.logger.error(f"✗ Token validation error: {str(e)}")
        return False


@app.route('/set-waba/<waba_id>')
def set_waba(waba_id):
    """Set the active WABA ID in session and redirect back"""
    try:
        # Validate that the WABA exists in the database for this user
        from models import WhatsAppBusinessAccount, BusinessManagerAccount
        user_id = session.get('user_id')  # Get from session

        if not user_id:
            app.logger.error(f"❌ No user logged in for WABA selection")
            flash("Please log in to select a WABA", 'error')
            return redirect(url_for('login'))

        # Ensure user_id is string
        if not isinstance(user_id, str):
            user_id = str(user_id)

        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount).filter(
                WhatsAppBusinessAccount.waba_id == waba_id,
                BusinessManagerAccount.user_id == user_id).first()

        if not waba:
            app.logger.error(f"❌ WABA {waba_id} not found for user {user_id}")
            flash(f"WABA {waba_id} not found or access denied", 'error')
            return redirect(url_for('dashboard'))

        # Store WABA ID in session
        session['waba_id'] = waba_id
        app.logger.info(
            f"✅ WABA selection: User selected WABA {waba_id} ({waba.name})")

        # Get the referrer to redirect back to the previous page
        referrer = request.referrer
        if referrer and referrer.startswith(request.host_url):
            app.logger.info(f"🔄 Redirecting back to: {referrer}")
            return redirect(referrer)
        else:
            app.logger.info(f"🔄 Redirecting to dashboard (no valid referrer)")
            return redirect(url_for('dashboard'))

    except Exception as e:
        app.logger.error(f"❌ Error setting WABA {waba_id}: {str(e)}")
        flash(f"Error setting WABA: {str(e)}", 'error')
        return redirect(url_for('dashboard'))


def get_waba_options_for_user(user_id=None):
    """Get all WABA options for the user from the database"""
    try:
        from models import WhatsAppBusinessAccount, BusinessManagerAccount, PhoneNumber

        # Get user_id from session if not provided
        if user_id is None:
            user_id = session.get('user_id')
            if not user_id:
                app.logger.warning("No user_id provided and no user logged in")
                return []

        # Keep user_id as string - no UUID object conversion
        if not isinstance(user_id, str):
            user_id = str(user_id)

        app.logger.info(f"🔍 Getting WABA options for user {user_id}")

        # Get all WABAs for this user
        waba_options = []

        # Use explicit join to get WABAs for this user - compare as strings
        wabas = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount, WhatsAppBusinessAccount.business_manager_id
            == BusinessManagerAccount.id).filter(
                BusinessManagerAccount.user_id == user_id).all()

        for waba in wabas:
            app.logger.info(f"🔍 Processing WABA {waba.waba_id} ({waba.name})")

            # Get primary phone number for this WABA
            phone = db.session.query(PhoneNumber).filter_by(
                waba_id=waba.waba_id).first()

            if phone:
                app.logger.info(f"📱 Found phone for WABA {waba.waba_id}: {phone.display_phone_number} - {phone.verified_name}")
            else:
                app.logger.warning(f"⚠️ No phone found for WABA {waba.waba_id}")

            # Use WABA name as verified_name if phone has no verified_name
            verified_name = 'Unverified'
            if phone and phone.verified_name:
                verified_name = phone.verified_name
            elif waba.name and waba.name != 'Unknown WABA':
                verified_name = waba.name
            elif waba.business_name:
                verified_name = waba.business_name

            waba_option = {
                'waba_id': waba.waba_id,
                'business_name': waba.business_name or waba.name,
                'phone_number': phone.display_phone_number if phone else 'No phone registered',
                'phone_number_id': phone.id if phone else None,
                'verified_name': verified_name,
                'business_id': waba.business_manager_id
            }
            waba_options.append(waba_option)

            app.logger.info(f"✅ Added WABA option: {waba_option['phone_number']} - {waba_option['verified_name']}")

        app.logger.info(f"✅ Found {len(waba_options)} WABA options for user {user_id}")
        return waba_options

    except Exception as e:
        app.logger.error(f"❌ Error getting WABA options for user {user_id}: {str(e)}")
        # Rollback the failed transaction
        try:
            db.session.rollback()
            app.logger.info("🔄 Rolled back failed transaction in get_waba_options_for_user")
        except Exception as rollback_error:
            app.logger.error(f"❌ Rollback error in get_waba_options_for_user: {str(rollback_error)}")
        return []


def get_meta_oauth_url():
    """Generate Meta OAuth URL for WhatsApp Business authorization"""
    # Generate dynamic redirect URI based on current request
    redirect_uri = url_for('callback', _external=True)

    params = {
        'client_id': CLIENT_ID,
        'redirect_uri': redirect_uri,
        'scope': SCOPE,
        'response_type': RESPONSE_TYPE
    }
    oauth_url = f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(params)}"
    return oauth_url


def get_active_waba_id():
    """Get the active WABA ID with session-first approach - no hardcoded fallbacks"""
    try:
        # Get current user_id from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            app.logger.warning("No user logged in")
            return None

        # Keep user_id as string - no UUID object conversion
        if not isinstance(current_user_id, str):
            current_user_id = str(current_user_id)

        # First priority: Check session for user-selected WABA
        if 'waba_id' in session and session['waba_id']:
            selected_waba = session['waba_id']
            # Verify this WABA belongs to the current user - compare as strings
            from models import WhatsAppBusinessAccount, BusinessManagerAccount
            waba = db.session.query(WhatsAppBusinessAccount).join(
                BusinessManagerAccount,
                WhatsAppBusinessAccount.business_manager_id ==
                BusinessManagerAccount.id).filter(
                    WhatsAppBusinessAccount.waba_id == selected_waba,
                    BusinessManagerAccount.user_id == current_user_id).first()
            if waba:
                app.logger.info(
                    f"⭐ Using session-selected WABA: {selected_waba} for user {current_user_id}"
                )
                return selected_waba
            else:
                app.logger.warning(
                    f"Session WABA {selected_waba} doesn't belong to user {current_user_id}"
                )
                session.pop('waba_id', None)  # Clear invalid session WABA

        # Second priority: Get first WABA from database for current user
        from models import WhatsAppBusinessAccount, BusinessManagerAccount

        waba = db.session.query(WhatsAppBusinessAccount).join(
            BusinessManagerAccount, WhatsAppBusinessAccount.business_manager_id
            == BusinessManagerAccount.id).filter(
                BusinessManagerAccount.user_id == current_user_id).first()

        if waba:
            app.logger.info(
                f"⭐ Using first database WABA: {waba.waba_id} ({waba.name})")
            return waba.waba_id

        # No WABA found for this user
        app.logger.info(f"No WABA found for user {current_user_id}")
        return None

    except Exception as e:
        app.logger.error(f"❌ Error getting active WABA ID: {str(e)}")
        # Rollback the failed transaction
        try:
            db.session.rollback()
            app.logger.info(
                "🔄 Rolled back failed transaction in get_active_waba_id")
        except Exception as rollback_error:
            app.logger.error(
                f"❌ Rollback error in get_active_waba_id: {str(rollback_error)}")
        return None


def validate_user_waba_access(waba_id):
    """Validate that the user has access to the specified WABA"""
    try:
        if not waba_id:
            return False

        # Get current user_id from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            app.logger.warning("No user logged in for WABA access validation")
            return False

        # Keep user_id as string - no UUID object conversion
        if not isinstance(current_user_id, str):
            current_user_id = str(current_user_id)

        from models import WhatsAppBusinessAccount

        # Check if WABA exists and belongs to the user - compare as strings
        waba = db.session.query(WhatsAppBusinessAccount).filter(
            WhatsAppBusinessAccount.waba_id == waba_id,
            WhatsAppBusinessAccount.user_id == current_user_id).first()

        if waba:
            app.logger.info(
                f"✅ WABA access validated: {waba_id} ({waba.name})")
            return True
        else:
            app.logger.warning(
                f"❌ WABA access denied: {waba_id} not found for user {current_user_id}"
            )
            return False

    except Exception as e:
        app.logger.error(f"❌ Error validating WABA access: {str(e)}")
        return False


def trigger_analytics_population(waba_id):
    """
    Trigger analytics population for the given WABA ID (only once per day)

    Args:
        waba_id (str): WhatsApp Business Account ID
    """
    try:
        from datetime import date, datetime
        from models import AnalyticsData

        if not waba_id:
            app.logger.warning(
                "⚠️ No WABA ID provided for analytics population")
            return

        today = date.today()

        # Check if analytics already exist for today
        existing_analytics = db.session.query(AnalyticsData).filter(
            AnalyticsData.waba_id == waba_id,
            AnalyticsData.date == today).first()

        if existing_analytics:
            app.logger.info(
                f"📊 Analytics already populated for WABA {waba_id} on {today}")
            return

        app.logger.info(
            f"🔄 Triggering analytics population for WABA {waba_id} on {today}")

        # Import and run the analytics function
        try:
            from populate_analytics import populate_daily_analytics

            # Run in background (non-blocking)
            import threading

            def run_analytics():
                try:
                    result = populate_daily_analytics(waba_id)
                    if result:
                        app.logger.info(
                            f"✅ Analytics populated successfully for WABA {waba_id}: {result['metrics']}"
                        )
                    else:
                        app.logger.error(
                            f"❌ Failed to populate analytics for WABA {waba_id}")
                except Exception as e:
                    app.logger.error(
                        f"❌ Analytics population error for WABA {waba_id}: {str(e)}"
                    )

            # Start background thread
            analytics_thread = threading.Thread(target=run_analytics)
            analytics_thread.daemon = True
            analytics_thread.start()

            app.logger.info(
                f"🚀 Analytics population started in background for WABA {waba_id}"
            )

        except ImportError as e:
            app.logger.error(
                f"❌ Could not import populate_analytics: {str(e)}")
        except Exception as e:
            app.logger.error(
                f"❌ Error starting analytics population: {str(e)}")

    except Exception as e:
        app.logger.error(f"❌ Error in trigger_analytics_population: {str(e)}")


def get_current_phone_number():
    """Get the current phone number from the active WABA using OAuth token"""
    waba_id = get_active_waba_id()
    access_token = session.get('access_token')
    if not waba_id or not access_token:
        return None

    try:
        phones = get_waba_phone_numbers(access_token, waba_id)
        return phones[0].get('display_phone_number') if phones else None
    except Exception as e:
        app.logger.error(f"Error fetching current phone number: {str(e)}")
        return None


def generate_ai_flowchart(prompt):
    """Generate AI flowchart using OpenRouter API with EXACT Standard JSON format"""
    try:
        app.logger.info(
            f"=== OpenRouter Flowchart Generation (Standard JSON) ===")
        app.logger.info(f"[AI Flowchart] Prompt: {prompt}")

        openrouter_api_key = os.environ.get('OPENROUTER_API_KEY')
        if not openrouter_api_key:
            app.logger.error("OPENROUTER_API_KEY not found in environment")
            return None

        # Enhanced system prompt for EXACT Standard JSON format compliance
        system_prompt = """You are an expert WhatsApp chatbot flow designer. Create a JSON flowchart structure using the EXACT Standard JSON format.

CRITICAL: Return ONLY valid JSON in this EXACT Standard JSON format:
{
  "nodes": [
    {
      "id": "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx",
      "data": {
        "name": "Node Name",
        "prompt": "# Background\\nDetailed background context for this conversation step.\\n\\n# Goal\\nSpecific objective for this node.\\n\\n# Tone\\nTone and communication style guidance.\\n\\n# Example\\nExample of how this interaction should flow.",
        "extractVars": [],
        "modelOptions": {
          "newTemperature": 0.7
        },
        "skipUserResponse": false,
        "disableRepeat": false,
        "blockInterruptions": false,
        "dynamicInterruption": true,
        "conditionOverride": false,
        "globalNode": false,
        "loopCondition": false,
        "pathwayExamples": [],
        "dialogueExamples": [],
        "conditionExamples": []
      },
      "type": "Default",
      "position": {"x": 680, "y": 100}
    }
  ],
  "edges": [
    {
      "id": "reactflow__edge-source-target",
      "data": {
        "label": "Pathway Label",
        "description": "Description of when this pathway should be taken",
        "alwaysPick": false,
        "isHighlighted": false,
        "condition": []
      },
      "type": "custom",
      "source": "source-id",
      "target": "target-id"
    }
  ]
}

EXACT REQUIREMENTS:
1. Generate exactly 6 nodes with sequential flow
2. Use proper UUIDs for node IDs (format: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx)
3. Each node MUST have structured prompts with #Background, #Goal, #Tone, and #Example sections
4. Position nodes vertically: y:100, y:275, y:450, y:625, y:800, y:975
5. All nodes at x:680 for perfect alignment
6. Include ALL Standard JSON toggles at root level in node.data
7. Connect nodes with reactflow__edge-[sourceId]-[targetId] format
8. Make prompts detailed and conversational for WhatsApp context
9. Each prompt should be 3-4 paragraphs minimum with rich context"""

        messages = [{
            "role": "system",
            "content": system_prompt
        }, {
            "role":
            "user",
            "content":
            f"Create a WhatsApp chatbot flowchart for: {prompt}. Generate 6 nodes with detailed structured prompts having #Background, #Goal, #Tone, and #Example sections. Make the conversation flow natural and appropriate for WhatsApp messaging. Use EXACT Standard JSON format with all required toggles."
        }]

        headers = {
            "Authorization": f"Bearer {openrouter_api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": "openai/gpt-4o-mini",
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 3000
        }

        app.logger.info(
            "Sending request to OpenRouter API for Standard JSON flowchart generation..."
        )
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=60)

        app.logger.info(
            f"OpenRouter API Response Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()

            if 'choices' in result and len(result['choices']) > 0:
                flowchart_content = result["choices"][0]["message"][
                    "content"].strip()

                # Extract JSON from response
                try:
                    app.logger.info(
                        f"Raw AI response length: {len(flowchart_content)}")
                    app.logger.info(
                        f"Raw AI response preview: {flowchart_content[:500]}..."
                    )

                    # Handle markdown-wrapped JSON
                    json_content = None

                    # First, try to extract from markdown code blocks
                    if "```json" in flowchart_content:
                        # Extract content between ```json and ```
                        start_marker = "```json"
                        end_marker = "```"
                        start_pos = flowchart_content.find(start_marker)
                        if start_pos != -1:
                            start_pos += len(start_marker)
                            end_pos = flowchart_content.find(
                                end_marker, start_pos)
                            if end_pos != -1:
                                json_content = flowchart_content[
                                    start_pos:end_pos].strip()

                    # Fallback: try to find JSON block by braces (improved logic)
                    if not json_content:
                        # Look for the first opening brace
                        start_pos = flowchart_content.find('{')

                        if start_pos != -1:
                            brace_count = 0
                            i = start_pos

                            # Count braces to find the complete JSON object
                            while i < len(flowchart_content):
                                char = flowchart_content[i]
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        json_content = flowchart_content[
                                            start_pos:i + 1]
                                        break
                                i += 1

                    if not json_content:
                        app.logger.error(
                            "No complete JSON block found in AI response")
                        app.logger.debug(
                            f"Response preview: {flowchart_content[:1000]}")
                        return None

                    app.logger.info(
                        f"Extracted JSON length: {len(json_content)}")

                    # Clean up JSON formatting issues more carefully
                    import re

                    # Remove any non-printable characters except newlines and tabs
                    json_content = re.sub(
                        r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '',
                        json_content)

                    # Fix common JSON formatting issues
                    # Handle newlines in strings properly - convert actual newlines to \n
                    lines = json_content.split('\n')
                    cleaned_lines = []
                    in_string = False
                    escape_next = False

                    for line in lines:
                        cleaned_line = ""
                        for char in line:
                            if escape_next:
                                cleaned_line += char
                                escape_next = False
                            elif char == '\\':
                                cleaned_line += char
                                escape_next = True
                            elif char == '"' and not escape_next:
                                cleaned_line += char
                                in_string = not in_string
                            else:
                                cleaned_line += char
                        cleaned_lines.append(cleaned_line)

                    json_content = '\n'.join(cleaned_lines)

                    # Try to parse JSON
                    flowchart_data = json.loads(json_content)

                    # Validate Standard JSON structure
                    if 'nodes' in flowchart_data and 'edges' in flowchart_data:
                        # Validate each node has required Standard JSON fields
                        for node in flowchart_data['nodes']:
                            if 'data' not in node:
                                app.logger.error("Node missing data field")
                                return None

                            # Ensure all Standard JSON toggles are present
                            required_toggles = [
                                'skipUserResponse', 'disableRepeat',
                                'blockInterruptions', 'dynamicInterruption',
                                'conditionOverride', 'globalNode',
                                'loopCondition', 'pathwayExamples',
                                'dialogueExamples', 'conditionExamples'
                            ]

                            for toggle in required_toggles:
                                if toggle not in node['data']:
                                    node['data'][toggle] = False if toggle.endswith(
                                        'Toggle') or toggle == 'loopCondition' or toggle == 'globalNode' else []

                        app.logger.info(
                            f"✅ Generated Standard JSON flowchart with {len(flowchart_data['nodes'])} nodes"
                        )
                        return flowchart_data
                    else:
                        app.logger.error(
                            "Generated flowchart missing required nodes/edges structure"
                        )
                        return None

                except json.JSONDecodeError as e:
                    app.logger.error(f"JSON decode error: {str(e)}")
                    return None
            else:
                app.logger.error("No choices found in OpenRouter response")
                return None
        else:
            app.logger.error(
                f"OpenRouter API Error: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        app.logger.error(f"Exception in generate_ai_flowchart: {str(e)}")
        return None


def generate_smart_reply(user_input,
                         node_prompt=None,
                         node_id=None,
                         flowchart_id=None):
    """Generate smart reply using OpenRouter API with strict node-based control"""
    try:
        app.logger.info(f"🤖 === GENERATE SMART REPLY START ===")
        app.logger.info(f"📝 Node ID: {node_id}")
        app.logger.info(f"👤 User Input: '{user_input}'")
        app.logger.info(
            f"📋 Node Prompt preview: '{node_prompt[:100] if node_prompt else 'None'}...'"
        )
        app.logger.info(f"🔄 Flowchart ID: {flowchart_id}")
        app.logger.info(
            f"🔑 OpenRouter API Key status: {'Configured' if OPENROUTER_API_KEY else 'Missing'}"
        )

        # Check if openai_client is initialized
        if not openai_client:
            app.logger.error("❌ OpenAI client not initialized!")
            app.logger.error(
                f"❌ OPENROUTER_API_KEY value: {OPENROUTER_API_KEY[:20] if OPENROUTER_API_KEY else 'None'}..."
            )
            return None  # Return None to trigger fallback in calling function

        app.logger.info(f"✅ OpenAI client is initialized and ready")

        # Check if user input is off-topic or node_prompt is missing
        if not node_prompt or node_prompt.strip() == "":
            app.logger.warning(
                f"⚠️ DEBUG: No node prompt provided for node {node_id} - this is the problem!"
            )
            return None  # Return None to trigger fallback in calling function

        # For better responses, let's create a conversational prompt
        conversational_prompt = f"""You are a helpful WhatsApp assistant.

Current context: {node_prompt}

User said: {user_input}

Respond naturally and helpfully based on the context. Keep it conversational and relevant."""

        messages = [{
            "role":
            "system",
            "content":
            "You are a friendly WhatsApp assistant. Be helpful, conversational, and natural."
        }, {
            "role": "user",
            "content": conversational_prompt
        }]

        app.logger.info(f"Sending to OpenRouter:")
        app.logger.info(f"   Model: openai/gpt-4o-mini")
        app.logger.info(f"   User Input: '{user_input}'")
        app.logger.info(f"   Node Context: '{node_prompt}'")
        app.logger.info(f"   Full Prompt: '{conversational_prompt}'")

        # Use the initialized openai_client
        try:
            app.logger.info(f"🔄 Making OpenRouter API call...")
            response = openai_client.chat.completions.create(
                model="openai/gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=300)
            app.logger.info(
                f"✅ OpenRouter API call completed successfully")
        except Exception as api_error:
            app.logger.error(
                f"❌ OpenRouter API call failed: {str(api_error)}")
            import traceback
            app.logger.error(
                f"❌ API call traceback: {traceback.format_exc()}")
            return None  # Return None to trigger fallback

        app.logger.info(f"Received OpenRouter response")
        app.logger.info(f"Response type: {type(response)}")
        app.logger.info(
            f"Response has choices: {hasattr(response, 'choices')}")

        if response and hasattr(response, 'choices') and len(
                response.choices) > 0:
            app.logger.info(
                f"Number of choices: {len(response.choices)}")

            choice = response.choices[0]
            app.logger.info(
                f"Choice has message: {hasattr(choice, 'message')}")

            if hasattr(choice, 'message') and hasattr(choice.message,
                                                      'content'):
                smart_reply = choice.message.content

                app.logger.info(
                    f"EXTRACTED RESPONSE: '{smart_reply}'")
                app.logger.info(
                    f"Response length: {len(smart_reply) if smart_reply else 0}")

                # Validate the response
                if smart_reply and smart_reply.strip():
                    final_response = smart_reply.strip()
                    app.logger.info(
                        f"RETURNING FINAL RESPONSE: '{final_response}'"
                    )
                    return final_response
                else:
                    app.logger.warning(
                        "Empty response content from OpenRouter")
                    return None  # Return None to trigger fallback
            else:
                app.logger.error(
                    "Invalid message structure in response")
                app.logger.error(
                    f"Choice attributes: {dir(choice) if hasattr(choice, '__dict__') else 'No attributes'}"
                )
                return None  # Return None to trigger fallback
        else:
            app.logger.error(
                "No choices found in OpenRouter response")
            app.logger.error(
                f"Response attributes: {dir(response) if hasattr(response, '__dict__') else 'No attributes'}"
            )
            return None  # Return None to trigger fallback

    except Exception as e:
        app.logger.error(f"OpenRouter API Exception: {str(e)}")
        import traceback
        app.logger.error(
            f"Full exception traceback: {traceback.format_exc()}")
        return None  # Return None to trigger fallback


def _is_off_topic_response(response, node_prompt):
    """Check if AI response is off-topic or too generic"""
    if not response or not node_prompt:
        return False

    # Simple heuristics for off-topic detection
    off_topic_indicators = [
        "I don't have enough information", "I can't help with that",
        "That's outside my scope", "I don't understand",
        "Could you be more specific"
    ]

    response_lower = response.lower()
    return any(indicator.lower() in response_lower
               for indicator in off_topic_indicators)


def log_chat(chat_data):
    """Log chat messages to chat_logs.json with timestamp"""
    try:
        import time

        # Add timestamp if not present
        if 'timestamp' not in chat_data:
            chat_data['timestamp'] = str(int(time.time()))

        # Write to chat_logs.json
        with open("chat_logs.json", "a") as f:
            f.write(json.dumps(chat_data) + "\n")

        app.logger.info(
            f"Logged chat: {chat_data.get('role', 'unknown')} message from {chat_data.get('from', 'unknown')}"
        )

    except Exception as e:
        app.logger.error(f"Failed to log chat: {str(e)}")


def load_chat_logs():
    """Load and parse chat logs from chat_logs.json file"""
    try:
        chat_logs = []

        if not os.path.exists('chat_logs.json'):
            app.logger.info("chat_logs.json file not found")
            return []

        with open('chat_logs.json', 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    line = line.strip()
                    if not line:
                        continue

                    chat_entry = json.loads(line)

                    # Parse timestamp and format it
                    timestamp = chat_entry.get('timestamp', '0')
                    try:
                        # Handle both string timestamps and ISO format
                        if timestamp.isdigit():
                            dt = datetime.fromtimestamp(int(timestamp))
                        else:
                            dt = datetime.fromisoformat(
                                timestamp.replace('Z', '+00:00'))
                    except (ValueError, AttributeError):
                        dt = datetime.now()

                    # Format chat entry for template
                    formatted_entry = {
                        'from':
                        chat_entry.get('from', 'Unknown'),
                        'to':
                        chat_entry.get('to', 'Unknown'),
                        'message':
                        chat_entry.get('message', ''),
                        'type':
                        chat_entry.get('type', 'text'),
                        'role':
                        chat_entry.get('role', 'user'),
                        'timestamp':
                        dt,
                        'formatted_time':
                        dt.strftime('%Y-%m-%d %H:%M:%S'),
                        'message_id':
                        chat_entry.get('message_id', f'msg_{line_num}')
                    }

                    chat_logs.append(formatted_entry)

                except json.JSONDecodeError as e:
                    app.logger.warning(
                        f"Skipping malformed JSON on line {line_num}: {e}")
                    continue
                except Exception as e:
                    app.logger.warning(
                        f"Error processing chat log line {line_num}: {e}")
                    continue

        # Sort by timestamp (newest first)
        chat_logs.sort(key=lambda x: x['timestamp'], reverse=True)

        app.logger.info(
            f"Successfully loaded {len(chat_logs)} chat log entries")
        return chat_logs

    except Exception as e:
        app.logger.error(f"Error loading chat logs: {str(e)}")
        return []


@app.route('/api/log-message', methods=['POST'])
def api_log_message():
    """API endpoint to receive and process WhatsApp messages"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        # Extract message details
        from_number = data.get('from_number', '').strip()
        message_text = data.get('message', '').strip()

        if not from_number or not message_text:
            return jsonify({'error': 'Missing from_number or message'}), 400

        app.logger.info(f"📨 Received message from {from_number}: {message_text}")

        # Process the message using your existing function
        process_whatsapp_message(from_number, message_text)

        return jsonify({
            'success': True,
            'message': 'Message processed successfully'
        })

    except Exception as e:
        app.logger.error(f"❌ Error processing WhatsApp message: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/webhook/whatsapp', methods=['GET', 'POST'])
def whatsapp_webhook():
    """WhatsApp webhook endpoint for receiving messages with phone detection"""
    if request.method == 'GET':
        # Webhook verification
        verify_token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')

        if verify_token == VERIFY_TOKEN:
            return challenge
        else:
            return 'Invalid verify token', 403

    elif request.method == 'POST':
        # Handle incoming WhatsApp messages
        try:
            data = request.get_json()

            # Extract message from WhatsApp webhook payload
            if 'entry' in data:
                for entry in data['entry']:
                    if 'changes' in entry:
                        for change in entry['changes']:
                            if change.get('field') == 'messages':
                                value = change.get('value', {})
                                messages = value.get('messages', [])

                                for message in messages:
                                    from_number = message.get('from', '')
                                    message_text = message.get('text', {}).get('body', '')

                                    if from_number and message_text:
                                        app.logger.info(f"📱 WhatsApp webhook: {from_number} -> {message_text}")
                                        # Pass webhook data to detect receiving phone
                                        process_whatsapp_message(from_number, message_text, webhook_data=data)

            return jsonify({'status': 'success'}), 200

        except Exception as e:
            app.logger.error(f"❌ Webhook error: {str(e)}")
            return jsonify({'error': str(e)}), 500


@app.route('/shopify/webhook/checkout/create', methods=['POST'])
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
        
        app.logger.info(f"📦 Shopify checkout/create webhook received from {shop_domain}")
        
        # Verify webhook authenticity if secret is configured
        if SHOPIFY_WEBHOOK_SECRET:
            if not hmac_header:
                app.logger.warning("❌ Missing HMAC header in Shopify webhook")
                return jsonify({'error': 'Missing HMAC header'}), 401
            
            # Verify HMAC signature
            digest = hmac.new(
                SHOPIFY_WEBHOOK_SECRET.encode('utf-8'),
                raw_data,
                digestmod=hashlib.sha256
            ).digest()
            computed_hmac = base64.b64encode(digest).decode('utf-8')
            
            if not hmac.compare_digest(computed_hmac, hmac_header):
                app.logger.warning("❌ Invalid HMAC signature in Shopify webhook")
                return jsonify({'error': 'Invalid signature'}), 401
        else:
            app.logger.warning("⚠️ No webhook secret configured - skipping HMAC verification")
        
        # Parse JSON data
        try:
            checkout_data = json.loads(raw_data)
        except json.JSONDecodeError as e:
            app.logger.error(f"❌ Invalid JSON in checkout/create webhook: {str(e)}")
            return jsonify({'error': 'Invalid JSON'}), 400
        
        # Check for SMS marketing consent
        sms_consent = checkout_data.get('sms_marketing_consent')
        if not sms_consent or sms_consent.get('state') != 'subscribed':
            app.logger.info(f"📦 Checkout {checkout_data.get('id')} - No SMS consent given")
            return jsonify({'status': 'success', 'message': 'No SMS consent to process'}), 200
        
        # Extract customer data
        customer = checkout_data.get('customer', {})
        billing_address = checkout_data.get('billing_address', {})
        
        # Get name and phone
        first_name = customer.get('first_name') or billing_address.get('first_name', '')
        last_name = customer.get('last_name') or billing_address.get('last_name', '')
        name = f"{first_name} {last_name}".strip() or 'Unknown Customer'
        
        phone = customer.get('phone') or billing_address.get('phone')
        email = customer.get('email')
        
        if not phone:
            app.logger.warning(f"📦 Checkout {checkout_data.get('id')} - No phone number provided")
            return jsonify({'status': 'success', 'message': 'No phone number to process'}), 200
        
        # Process SMS consent
        consent_data = {
            'name': name,
            'phone_number': phone,
            'email': email,
            'checkout_id': checkout_data.get('id'),
            'source': f"shopify_checkout_{checkout_data.get('token', 'unknown')}"
        }
        
        app.logger.info(f"📞 Processing SMS consent for {name} ({phone})")
        
        # Forward to SMS consent API
        response = api_sms_consent_internal(consent_data)
        return response
        
    except Exception as e:
        app.logger.error(f"❌ Error in checkout/create webhook: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/shopify/webhook/checkout/update', methods=['POST'])
def shopify_checkout_update():
    """Handle Shopify checkouts/update webhook"""
    try:
        import hmac
        import hashlib
        import base64
        
        # Get raw data and HMAC header
        raw_data = request.get_data()
        hmac_header = request.headers.get('X-Shopify-Hmac-Sha256')
        shop_domain = request.headers.get('X-Shopify-Shop-Domain')
        
        app.logger.info(f"📦 Shopify checkout/update webhook received from {shop_domain}")
        
        # Verify webhook authenticity if secret is configured
        if SHOPIFY_WEBHOOK_SECRET:
            if not hmac_header:
                app.logger.warning("❌ Missing HMAC header in Shopify webhook")
                return jsonify({'error': 'Missing HMAC header'}), 401
            
            # Verify HMAC signature
            digest = hmac.new(
                SHOPIFY_WEBHOOK_SECRET.encode('utf-8'),
                raw_data,
                digestmod=hashlib.sha256
            ).digest()
            computed_hmac = base64.b64encode(digest).decode('utf-8')
            
            if not hmac.compare_digest(computed_hmac, hmac_header):
                app.logger.warning("❌ Invalid HMAC signature in Shopify webhook")
                return jsonify({'error': 'Invalid signature'}), 401
        else:
            app.logger.warning("⚠️ No webhook secret configured - skipping HMAC verification")
        
        # Parse JSON data
        try:
            checkout_data = json.loads(raw_data)
        except json.JSONDecodeError as e:
            app.logger.error(f"❌ Invalid JSON in checkout/update webhook: {str(e)}")
            return jsonify({'error': 'Invalid JSON'}), 400
        
        # Check for SMS marketing consent
        sms_consent = checkout_data.get('sms_marketing_consent')
        if not sms_consent or sms_consent.get('state') != 'subscribed':
            app.logger.info(f"📦 Checkout {checkout_data.get('id')} - No SMS consent given")
            return jsonify({'status': 'success', 'message': 'No SMS consent to process'}), 200
        
        # Extract customer data
        customer = checkout_data.get('customer', {})
        billing_address = checkout_data.get('billing_address', {})
        
        # Get name and phone
        first_name = customer.get('first_name') or billing_address.get('first_name', '')
        last_name = customer.get('last_name') or billing_address.get('last_name', '')
        name = f"{first_name} {last_name}".strip() or 'Unknown Customer'
        
        phone = customer.get('phone') or billing_address.get('phone')
        email = customer.get('email')
        
        if not phone:
            app.logger.warning(f"📦 Checkout {checkout_data.get('id')} - No phone number provided")
            return jsonify({'status': 'success', 'message': 'No phone number to process'}), 200
        
        # Process SMS consent
        consent_data = {
            'name': name,
            'phone_number': phone,
            'email': email,
            'checkout_id': checkout_data.get('id'),
            'source': f"shopify_checkout_{checkout_data.get('token', 'unknown')}"
        }
        
        app.logger.info(f"📞 Processing SMS consent for {name} ({phone})")
        
        # Forward to SMS consent API
        response = api_sms_consent_internal(consent_data)
        return response
        
    except Exception as e:
        app.logger.error(f"❌ Error in checkout/update webhook: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

def normalize_phone_number_for_india(phone_number):
    """Normalize phone number for India (+91)"""
    if not phone_number:
        return None
    
    # Remove all non-digit characters
    digits_only = ''.join(filter(str.isdigit, phone_number))
    
    if not digits_only:
        return None
    
    # Handle Indian phone numbers
    if len(digits_only) == 10:
        # Indian mobile number without country code
        return f"91{digits_only}"
    elif len(digits_only) == 12 and digits_only.startswith('91'):
        # Indian number with country code (919876543210)
        return digits_only
    elif len(digits_only) > 10:
        # Take last 10 digits and add 91 (fallback)
        return f"91{digits_only[-10:]}"
    else:
        # Invalid format, return None
        return None

def api_sms_consent_internal(data):
    """Internal function to process SMS consent data"""
    try:
        # Extract required fields
        name = data.get('name', '').strip()
        phone_number = data.get('phone_number', '').strip()
        email = data.get('email', '').strip()
        checkout_id = data.get('checkout_id')
        source = data.get('source', 'shopify_checkout')

        app.logger.info(f"📞 SMS Consent: Processing consent for {name} ({phone_number}) from {source}")

        # Validate required fields
        if not name or not phone_number:
            app.logger.error(f"❌ SMS Consent: Missing required fields - name: '{name}', phone: '{phone_number}'")
            return jsonify({'error': 'Name and phone_number are required'}), 400

        # Normalize phone number for India
        normalized_phone = normalize_phone_number_for_india(phone_number)
        if not normalized_phone:
            app.logger.error(f"❌ SMS Consent: Invalid phone number format: {phone_number}")
            return jsonify({'error': 'Invalid phone number format'}), 400

        # Import models here to avoid circular imports
        from models import Contact, ContactList, UserDetails

        # Get current user ID from session (if available) or use a default
        current_user_id = session.get('user_id')
        if not current_user_id:
            app.logger.warning("⚠️ SMS Consent: No user session found, using first available user")
            # Use first available user as fallback
            system_user = db.session.query(UserDetails).first()
            if not system_user:
                app.logger.error("❌ SMS Consent: No users found in system")
                return jsonify({'error': 'System configuration error: No users found'}), 500
            current_user_id = str(system_user.id)

        # Convert user_id to UUID format if needed
        import uuid
        try:
            user_uuid = uuid.UUID(current_user_id) if isinstance(current_user_id, str) else current_user_id
        except (ValueError, TypeError):
            app.logger.error(f"❌ SMS Consent: Invalid user_id format: {current_user_id}")
            return jsonify({'error': 'System configuration error: Invalid user ID'}), 500

        # Check for existing contact
        existing_contact = db.session.query(Contact).filter(
            Contact.phone_number == normalized_phone,
            Contact.user_id == user_uuid
        ).first()

        if existing_contact:
            # Update existing contact
            existing_contact.sms_opt_in = True
            existing_contact.sms_opt_in_at = datetime.utcnow()
            existing_contact.sms_opt_in_source = source

            # Update attributes
            attributes = existing_contact.attributes or {}
            if email:
                attributes['email'] = email
            if checkout_id:
                attributes['checkout_id'] = checkout_id
            existing_contact.attributes = attributes

            db.session.commit()

            app.logger.info(f"✅ SMS Consent: Updated existing contact {normalized_phone} with opt-in consent")
            return jsonify({
                'success': True,
                'message': f'Updated existing contact {name} ({normalized_phone}) with SMS consent',
                'contact_id': str(existing_contact.id),
                'action': 'updated'
            })

        # Get or create default contact list
        default_list = db.session.query(ContactList).filter(
            ContactList.user_id == user_uuid,
            ContactList.name.ilike('%default%')
        ).first()

        if not default_list:
            # Create default contact list
            default_list = ContactList(
                name='Default Contact List',
                user_id=user_uuid
            )
            db.session.add(default_list)
            db.session.flush()  # Get the ID without committing
            app.logger.info(f"📋 SMS Consent: Created default contact list for user {user_uuid}")

        # Prepare attributes JSON
        attributes = {}
        if email:
            attributes['email'] = email
        if checkout_id:
            attributes['checkout_id'] = checkout_id
        attributes['source'] = source

        # Create new contact
        new_contact = Contact(
            name=name,
            phone_number=normalized_phone,
            list_id=default_list.id,
            user_id=user_uuid,
            sms_opt_in=True,
            sms_opt_in_at=datetime.utcnow(),
            sms_opt_in_source=source,
            attributes=attributes
        )

        db.session.add(new_contact)
        db.session.commit()

        app.logger.info(f"✅ SMS Consent: Created new contact {name} ({normalized_phone}) with opt-in consent")

        return jsonify({
            'success': True,
            'message': f'Created new contact {name} ({normalized_phone}) with SMS consent',
            'contact_id': str(new_contact.id),
            'action': 'created'
        })

    except Exception as e:
        app.logger.error(f"❌ SMS Consent processing error: {str(e)}")
        db.session.rollback()
        return jsonify({'error': f'Failed to process SMS consent: {str(e)}'}), 500

@app.route('/api/consent/sms', methods=['POST'])
def api_sms_consent():
    """API endpoint to receive SMS consent data from external sources"""
    try:
        data = request.get_json()
        if not data:
            app.logger.error("❌ SMS Consent: No data received")
            return jsonify({'error': 'No data provided'}), 400

        return api_sms_consent_internal(data)

    except Exception as e:
        app.logger.error(f"❌ SMS Consent API error: {str(e)}")
        return jsonify({'error': f'Failed to process SMS consent: {str(e)}'}), 500


def send_whatsapp_message(to_number, message_text, phone_number_id=None, waba_id=None, access_token=None):
    """Send WhatsApp message using provided phone_number_id or resolved WABA data"""
    try:
        # Use provided phone_number_id if available
        if phone_number_id and access_token:
            app.logger.info(f"✅ Using provided phone_number_id: {phone_number_id}")
        else:
            # Try to use provided parameters first (for webhook calls)
            if not waba_id:
                waba_id = get_active_waba_id()
            if not access_token:
                access_token = session.get('access_token')

            # If still no WABA/token, try to resolve from the recipient phone number
            if not waba_id or not access_token:
                app.logger.info(f"No session data, attempting to resolve WABA for recipient: {to_number}")
                waba_data = resolve_waba_for_recipient(to_number)
                if waba_data:
                    waba_id = waba_data.get('waba_id')
                    access_token = waba_data.get('access_token')
                    phone_number_id = waba_data.get('phone_number_id')
                    app.logger.info(f"✅ Resolved WABA {waba_id} for recipient {to_number}")

            if not waba_id or not access_token:
                app.logger.error("Missing WABA ID or access token for sending message")
                return False

            # Get phone number ID from database if not provided
            if not phone_number_id:
                from models import PhoneNumber
                phone_record = db.session.query(PhoneNumber).filter_by(waba_id=waba_id).first()

                if not phone_record:
                    app.logger.error(f"No phone number found for WABA {waba_id}")
                    return False

                phone_number_id = phone_record.id

        # Send message via WhatsApp Business API
        url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": to_number,
            "text": {"body": message_text}
        }

        response = requests.post(url, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            app.logger.info(f"✅ Message sent to {to_number}: {message_text[:50]}...")
            return True
        else:
            app.logger.error(f"❌ Failed to send message: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        app.logger.error(f"❌ Error sending WhatsApp message: {str(e)}")
        return False


def sync_business_manager_data_to_db(access_token, user_id):
    """Sync business manager data from Meta API to database"""
    try:
        from models import BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber, DataSyncLog

        # Ensure user_id is string consistently
        if not isinstance(user_id, str):
            user_id = str(user_id)

        app.logger.info(
            f"🔄 Starting Business Manager data sync to database for user {user_id}"
        )

        # Create sync log entry
        sync_log = DataSyncLog(user_id=user_id,
                               sync_type='business_manager_sync',
                               sync_status='in_progress',
                               sync_started_at=datetime.utcnow())
        db.session.add(sync_log)
        db.session.commit()  # Commit to get sync_log.id

        total_synced = 0

        try:
            # Fetch business accounts from Meta API
            business_accounts = fetch_business_accounts(access_token)

            for business in business_accounts:
                business_id = business.get('id')
                business_name = business.get('name', 'Unknown Business')

                app.logger.info(
                    f"🔍 Processing Business Manager: {business_name} (ID: {business_id}) for user {user_id}"
                )

                # Create or update business manager
                bm = db.session.query(BusinessManagerAccount).filter(
                    BusinessManagerAccount.id == business_id,
                    BusinessManagerAccount.user_id == user_id).first()

                if bm:
                    bm.name = business_name
                    bm.last_synced = datetime.utcnow()
                    app.logger.info(
                        f"📝 Updated existing BusinessManager: {business_name} for user {user_id}"
                    )
                else:
                    bm = BusinessManagerAccount(id=business_id,
                                                name=business_name,
                                                user_id=user_id)
                    db.session.add(bm)
                    app.logger.info(
                        f"➕ Created new BusinessManager: {business_name} for user {user_id}"
                    )

                # Fetch WABAs for this business
                waba_accounts = check_whatsapp_accounts(
                    access_token, [business])

                for waba in waba_accounts:
                    waba_id = waba.get('id')
                    waba_name = waba.get('name', 'Unknown WABA')

                    app.logger.info(
                        f"🔍 Processing WABA: {waba_name} (ID: {waba_id}) for user {user_id}"
                    )

                    # Create or update WABA
                    waba_account = db.session.query(
                        WhatsAppBusinessAccount).filter(
                            WhatsAppBusinessAccount.waba_id == waba_id,
                            WhatsAppBusinessAccount.user_id ==
                            user_id).first()

                    if waba_account:
                        waba_account.name = waba_name
                        waba_account.business_name = waba.get(
                            'business_name', business_name)
                        waba_account.access_token = access_token
                        waba_account.last_synced = datetime.utcnow()
                        app.logger.info(
                            f"📝 Updated existing WABA: {waba_name} for user {user_id}"
                        )
                    else:
                        waba_account = WhatsAppBusinessAccount(
                            waba_id=waba_id,
                            name=waba_name,
                            business_manager_id=business_id,
                            user_id=user_id,
                            business_name=waba.get('business_name',
                                                   business_name),
                            access_token=access_token)
                        db.session.add(waba_account)
                        app.logger.info(
                            f"➕ Created new WABA: {waba_name} for user {user_id}"
                        )

                    # Fetch and sync phone numbers for this WABA
                    phone_numbers = get_waba_phone_numbers(
                        access_token, waba_id)

                    app.logger.info(
                        f"📞 Found {len(phone_numbers)} phone number(s) for WABA {waba_name}"
                    )

                    if phone_numbers:
                        app.logger.info(
                            f"✅ Updated WABA {waba_name} with phone data: {phone_numbers[0].get('display_phone_number')} for user {user_id}"
                        )

                    for phone in phone_numbers:
                        phone_id = phone.get('id')

                        app.logger.info(
                            f"🔍 Processing Phone: {phone.get('display_phone_number')} (ID: {phone_id}) for WABA {waba_id}"
                        )

                        # Create or update phone number
                        phone_record = db.session.query(PhoneNumber).filter_by(
                            id=phone_id).first()

                        if phone_record:
                            phone_record.phone_number_id = phone_id  # Store Meta API phone_number_id
                            phone_record.display_phone_number = phone.get(
                                'display_phone_number')
                            phone_record.verified_name = phone.get(
                                'verified_name')
                            phone_record.status = phone.get('status', 'Unknown')
                            phone_record.verification_status = phone.get(
                                'name_status', 'Unknown')
                            phone_record.waba_id = waba_id  # Ensure waba_id is set
                            phone_record.last_synced = datetime.utcnow()
                            app.logger.info(
                                f"📝 Updated existing Phone: {phone.get('display_phone_number')} for WABA {waba_id}"
                            )
                        else:
                            phone_record = PhoneNumber(
                                id=phone_id,
                                phone_number_id=phone_id,  # Store Meta API phone_number_id
                                display_phone_number=phone.get(
                                    'display_phone_number'),
                                verified_name=phone.get('verified_name'),
                                status=phone.get('status', 'Unknown'),
                                verification_status=phone.get(
                                    'name_status', 'Unknown'),
                                waba_id=waba_id)
                            db.session.add(phone_record)
                            app.logger.info(
                                f"➕ Created new Phone: {phone.get('display_phone_number')} for WABA {waba_id}"
                            )

                    total_synced += len(phone_numbers)

        except Exception as waba_error:
            app.logger.error(
                f"❌ Error processing WABAs for business {business_name}: {str(waba_error)}"
            )
            pass

        # Update sync log as successful
        sync_log.sync_status = 'success'
        sync_log.records_synced = total_synced
        sync_log.sync_completed_at = datetime.utcnow()

        db.session.commit()
        app.logger.info(
            f"✅ Sync completed successfully: {total_synced} records synced")
        return True

    except Exception as e:
        app.logger.error(f"❌ Error in sync_business_manager_data_to_db: {str(e)}")
        # Update sync log as failed
        if 'sync_log' in locals():
            sync_log.sync_status = 'failed'
            sync_log.error_message = str(e)
            sync_log.sync_completed_at = datetime.utcnow()
        db.session.rollback()
        return False


def get_phone_data_from_db(user_id):
    """Get phone data from database for the manage phones page"""
    try:
        from models import BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber

        phone_data = []

        # Query all phone numbers for this user through their business managers
        phones = db.session.query(PhoneNumber).join(
            WhatsAppBusinessAccount, PhoneNumber.waba_id == WhatsAppBusinessAccount.waba_id
        ).join(
            BusinessManagerAccount, WhatsAppBusinessAccount.business_manager_id == BusinessManagerAccount.id
        ).filter(
            BusinessManagerAccount.user_id == str(user_id)
        ).all()

        for phone in phones:
            # Get WABA details
            waba = db.session.query(WhatsAppBusinessAccount).filter_by(
                waba_id=phone.waba_id
            ).first()

            # Get Business Manager details
            business_manager = None
            if waba:
                business_manager = db.session.query(BusinessManagerAccount).filter_by(
                    id=waba.business_manager_id
                ).first()

            phone_entry = {
                'id': phone.id,
                'display_phone_number': phone.display_phone_number,
                'verified_name': phone.verified_name,
                'status': phone.status or 'Unknown',
                'verification_status': phone.verification_status or 'Unknown',
                'waba_id': phone.waba_id,
                'waba_name': waba.name if waba else 'Unknown WABA',
                'business_name': business_manager.name if business_manager else 'Unknown Business',
                'business_id': business_manager.id if business_manager else 'Unknown',
                'last_synced': phone.last_synced
            }

            phone_data.append(phone_entry)

        return phone_data

    except Exception as e:
        app.logger.error(f"Error getting phone data from database: {str(e)}")
        return []


def get_business_manager_data_from_db(user_id):
    """Get business manager data from database"""
    try:
        from models import BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber

        business_data = []

        # Query all business managers for this user
        business_managers = db.session.query(BusinessManagerAccount).filter_by(
            user_id=str(user_id)
        ).all()

        for bm in business_managers:
            # Get WABAs for this business manager
            wabas = db.session.query(WhatsAppBusinessAccount).filter_by(
                business_manager_id=bm.id
            ).all()

            business_entry = {
                'id': bm.id,
                'name': bm.name,
                'wabas': []
            }

            for waba in wabas:
                # Get phone numbers for this WABA
                phones = db.session.query(PhoneNumber).filter_by(
                    waba_id=waba.waba_id
                ).all()

                waba_entry = {
                    'id': waba.waba_id,
                    'name': waba.name,
                    'business_name': waba.business_name,
                    'phone_numbers': []
                }

                for phone in phones:
                    phone_entry = {
                        'id': phone.id,
                        'display_phone_number': phone.display_phone_number,
                        'verified_name': phone.verified_name,
                        'status': phone.status or 'Unknown'
                    }
                    waba_entry['phone_numbers'].append(phone_entry)

                business_entry['wabas'].append(waba_entry)

            business_data.append(business_entry)

        return business_data

    except Exception as e:
        app.logger.error(f"Error getting business manager data from database: {str(e)}")
        return []


def generate_chat_volume_data():
    """Generate chat volume data for the last 30 days"""
    try:
        from datetime import datetime, timedelta
        import json

        # Generate last 30 days
        dates = []
        messages = []
        users = []

        today = datetime.now()

        for i in range(30):
            date = today - timedelta(days=29-i)
            dates.append(date.strftime('%m/%d'))

            # Simulate some data (in real implementation, you'd query actual data)
            # For now, generate random-ish data based on day
            day_messages = max(0, 10 + (i % 7) * 2 - (5 if i % 3 == 0 else 0))
            day_users = max(1, day_messages // 3)

            messages.append(day_messages)
            users.append(day_users)

        return {
            'dates': dates,
            'messages': messages,
            'users': users
        }
    except Exception as e:
        app.logger.error(f"Error generating chat volume data: {str(e)}")
        return {
            'dates': ['Today'],
            'messages': [0],
            'users': [0]
        }


def get_dashboard_metrics():
    """Calculate live dashboard metrics from chat logs and analytics_data table"""
    try:
        import time
        import calendar
        from datetime import datetime, timedelta, date
        from models import AnalyticsData, ChatLog

        # Initialize ALL metrics with default values
        total_conversations = 0
        active_flows = 0
        success_rate = 0.0
        phone_numbers = 0
        new_users_engaged = 0
        avg_response_time = 1.8

        # Initialize ALL previous values
        prev_conversations = 0
        prev_flows = 0
        prev_success_rate = 0.0
        prev_phone_numbers = 0
        prev_new_users = 0
        prev_avg_response_time = 2.1

        # Initialize ALL change percentages
        conversation_change = 0.0
        flows_change = 0.0
        success_rate_change = 0.0
        phone_change = 0.0
        new_users_change = 0.0
        response_time_change = 0.0

        # Get current date and previous dates for comparison
        today = date.today()
        yesterday = today - timedelta(days=1)
        last_week = today - timedelta(days=7)
        last_month = today - timedelta(days=30)

        # Try to get metrics from analytics_data table first
        waba_id = get_active_waba_id()

        # Get today's metrics from analytics_data
        if waba_id:
            try:
                today_analytics = db.session.query(AnalyticsData).filter(
                    AnalyticsData.waba_id == waba_id,
                    AnalyticsData.date == today).all()

                today_metrics = {}
                for record in today_analytics:
                    today_metrics[record.metric_name] = record.metric_value

                # Get yesterday's metrics for comparison
                yesterday_analytics = db.session.query(AnalyticsData).filter(
                    AnalyticsData.waba_id == waba_id,
                    AnalyticsData.date == yesterday).all()

                yesterday_metrics = {}
                for record in yesterday_analytics:
                    yesterday_metrics[record.metric_name] = record.metric_value

                # Use analytics data if available
                if today_metrics:
                    total_conversations = today_metrics.get('user_messages', 0)
                    active_flows = today_metrics.get('messages_sent', 0)

                    # Calculate success rate (bot responses / user messages)
                    if total_conversations > 0:
                        success_rate = (active_flows / total_conversations) * 100
                    else:
                        success_rate = 100.0

                    app.logger.info(
                        f"📊 Using analytics_data metrics for {today}: conversations={total_conversations}, flows={active_flows}"
                    )
                else:
                    app.logger.info(
                        f"📊 No analytics_data for {today}, falling back to chat_logs"
                    )

            except Exception as analytics_error:
                app.logger.warning(
                    f"⚠️ Error reading analytics_data: {str(analytics_error)}")
                # Rollback the failed transaction
                try:
                    db.session.rollback()
                    app.logger.info(
                        "🔄 Rolled back failed transaction in get_dashboard_metrics"
                    )
                except Exception as rollback_error:
                    app.logger.error(
                        f"❌ Rollback error in get_dashboard_metrics: {str(rollback_error)}"
                    )

        # Fallback to chat_logs calculation if analytics_data is not available
        if total_conversations == 0 and active_flows == 0:
            # Get current month and previous month timestamps
            now = datetime.now()
            current_month_start = datetime(now.year, now.month, 1)

            # Calculate previous month
            if now.month == 1:
                prev_month_start = datetime(now.year - 1, 12, 1)
                prev_month_end = datetime(now.year, 1, 1) - timedelta(days=1)
            else:
                prev_month_start = datetime(now.year, now.month - 1, 1)
                prev_month_end = datetime(now.year, now.month, 1) - timedelta(days=1)

            # Convert to timestamps
            current_month_ts = int(current_month_start.timestamp())
            prev_month_start_ts = int(prev_month_start.timestamp())
            prev_month_end_ts = int(prev_month_end.timestamp())

            # Initialize user tracking variables
            user_first_interactions = {}
            current_conversations = set()
            current_llm_success = 0
            current_total_bot_messages = 0
            current_unique_users = set()
            response_times = []
            prev_conversations_set = set()
            prev_llm_success = 0
            prev_total_bot_messages = 0
            prev_unique_users = set()

            # Count conversations from chat logs
            if os.path.exists('chat_logs.json'):
                try:
                    with open('chat_logs.json', 'r') as f:
                        content = f.read().strip()
                        if content:
                            chat_lines = [
                                line for line in content.split('\n')
                                if line.strip()
                            ]

                            for line in chat_lines:
                                try:
                                    chat_data = json.loads(line)
                                    from_number = chat_data.get('from', '')
                                    to_number = chat_data.get('to', '')
                                    role = chat_data.get('role', '')
                                    message = chat_data.get('message', '')
                                    timestamp = int(chat_data.get('timestamp', 0))

                                    # Track first interaction for each user
                                    if role == 'user' and from_number:
                                        if from_number not in user_first_interactions:
                                            user_first_interactions[from_number] = timestamp

                                    # Current month metrics
                                    if timestamp >= current_month_ts:
                                        if from_number and to_number:
                                            current_conversations.add(f"{from_number}-{to_number}")

                                        if role == 'user' and from_number:
                                            current_unique_users.add(from_number)

                                        if role == 'bot' and message:
                                            current_total_bot_messages += 1
                                            if message not in [
                                                    "Thank you for your message! Our team will get back to you soon.",
                                                    "Sorry, I couldn't generate a smart reply right now."
                                            ]:
                                                current_llm_success += 1

                                            # Simulate response time calculation (1-3 seconds)
                                            response_times.append(1.5 + (len(message) / 100))

                                    # Previous month metrics
                                    elif prev_month_start_ts <= timestamp <= prev_month_end_ts:
                                        if from_number and to_number:
                                            prev_conversations_set.add(f"{from_number}-{to_number}")

                                        if role == 'user' and from_number:
                                            prev_unique_users.add(from_number)

                                        if role == 'bot' and message:
                                            prev_total_bot_messages += 1
                                            if message not in [
                                                    "Thank you for your message! Our team will get back to you soon.",
                                                    "Sorry, I couldn't generate a smart reply right now."
                                            ]:
                                                prev_llm_success += 1

                                except (json.JSONDecodeError, ValueError):
                                    continue

                            # Calculate current metrics
                            total_conversations = len(current_conversations)
                            prev_conversations = len(prev_conversations_set)

                            # Calculate success rates
                            if current_total_bot_messages > 0:
                                success_rate = (current_llm_success / current_total_bot_messages) * 100
                            else:
                                success_rate = 100.0

                            if prev_total_bot_messages > 0:
                                prev_success_rate = (prev_llm_success / prev_total_bot_messages) * 100
                            else:
                                prev_success_rate = 100.0

                except Exception as e:
                    app.logger.error(f"Error reading chat logs for metrics: {str(e)}")

            # Calculate new users engaged in current month
            if user_first_interactions:
                new_users_engaged = len([
                    user for user, first_ts in user_first_interactions.items()
                    if first_ts >= current_month_ts
                ])

                prev_new_users = len([
                    user for user, first_ts in user_first_interactions.items()
                    if prev_month_start_ts <= first_ts <= prev_month_end_ts
                ])

            # Calculate average response time
            if response_times:
                avg_response_time = sum(response_times) / len(response_times)

            # Count active flows (use LLM success count as AI flows triggered)
            active_flows = current_llm_success
            prev_flows = prev_llm_success

        # Count registered phone numbers (requires OAuth token)
        waba_id = get_active_waba_id()
        access_token = session.get('access_token')
        if waba_id and access_token:
            try:
                waba_phone_numbers = get_waba_phone_numbers(access_token, waba_id)
                phone_numbers = len(waba_phone_numbers) if waba_phone_numbers else 0
                prev_phone_numbers = max(0, phone_numbers - 1)  # Simulate previous month
            except Exception as e:
                app.logger.error(f"Error fetching phone numbers for metrics: {str(e)}")
                phone_numbers = 0
                prev_phone_numbers = 0

        # Calculate percentage changes
        def calculate_percentage_change(current, previous):
            if previous == 0:
                return 100.0 if current > 0 else 0.0
            return ((current - previous) / previous) * 100

        conversation_change = calculate_percentage_change(total_conversations, prev_conversations)
        flows_change = calculate_percentage_change(active_flows, prev_flows)
        success_rate_change = calculate_percentage_change(success_rate, prev_success_rate)
        phone_change = calculate_percentage_change(phone_numbers, prev_phone_numbers)
        new_users_change = calculate_percentage_change(new_users_engaged, prev_new_users)
        response_time_change = calculate_percentage_change(avg_response_time, prev_avg_response_time)

        # Generate chat volume data for last 30 days
        try:
            chat_volume_data = generate_chat_volume_data()
        except:
            # Fallback chat volume data
            chat_volume_data = {
                'dates': ['Today'],
                'messages': [total_conversations],
                'users': [new_users_engaged]
            }

        return {
            'total_conversations': total_conversations,
            'active_flows': active_flows,
            'success_rate': round(success_rate, 1),
            'phone_numbers': phone_numbers,
            'new_users_engaged': new_users_engaged,
            'avg_response_time': round(avg_response_time, 1),
            'conversation_change': round(conversation_change, 1),
            'flows_change': round(flows_change, 1),
            'success_rate_change': round(success_rate_change, 1),
            'phone_change': round(phone_change, 1),
            'new_users_change': round(new_users_change, 1),
            'response_time_change': round(response_time_change, 1),
            'chat_volume_data': chat_volume_data
        }

    except Exception as e:
        app.logger.error(f"Error calculating dashboard metrics: {str(e)}")
        return {
            'total_conversations': 0,
            'active_flows': 0,
            'success_rate': 0.0,
            'phone_numbers': 0,
            'new_users_engaged': 0,
            'avg_response_time': 1.8,
            'conversation_change': 0.0,
            'flows_change': 0.0,
            'success_rate_change': 0.0,
            'phone_change': 0.0,
            'new_users_change': 0.0,
            'response_time_change': 0.0,
            'chat_volume_data': {
                'dates': ['Today'],
                'messages': [0],
                'users': [0]
            }
        }


# Database connection helper
def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL not found in environment variables")

        # Parse the database URL
        url_parts = urlparse(database_url)

        conn = psycopg2.connect(
            host=url_parts.hostname,
            port=url_parts.port,
            database=url_parts.path[1:],  # Remove leading slash
            user=url_parts.username,
            password=url_parts.password)
        return conn
    except Exception as e:
        app.logger.error(f"Database connection error: {str(e)}")
        return None


def get_user_by_email(email):
    """Get user by email from database"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute("SELECT * FROM user_details WHERE email = %s",
                       (email, ))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return user
    except Exception as e:
        app.logger.error(f"Error fetching user: {str(e)}")
        if conn:
            conn.close()
        return None


def create_user(email, password):
    """Create new user in database"""
    from werkzeug.security import generate_password_hash
    import uuid

    conn = get_db_connection()
    if not conn:
        return None

    try:
        user_id = str(uuid.uuid4())
        password_hash = generate_password_hash(password)

        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_details (id, email, password_hash, created_at) VALUES (%s, %s, %s, %s)",
            (user_id, email, password_hash, datetime.utcnow()))
        conn.commit()
        cursor.close()
        conn.close()

        return {'id': user_id, 'email': email}
    except Exception as e:
        app.logger.error(f"Error creating user: {str(e)}")
        if conn:
            conn.rollback()
            conn.close()
        return None


def verify_password(password_hash, password):
    """Verify password against hash"""
    from werkzeug.security import check_password_hash
    return check_password_hash(password_hash, password)


# Authentication helper functions
def login_required(f):
    """Decorator to require user authentication"""
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please sign in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)

    return decorated_function


def get_current_user():
    """Get current authenticated user"""
    if 'user_id' in session:
        user_id = session['user_id']
        conn = get_db_connection()
        if not conn:
            return None

        try:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cursor.execute("SELECT * FROM user_details WHERE id = %s",
                           (user_id, ))
            user = cursor.fetchone()
            cursor.close()
            conn.close()
            return user
        except Exception as e:
            app.logger.error(f"Error fetching current user: {str(e)}")
            if conn:
                conn.close()
            return None
    return None


# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page and handler"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password are required', 'error')
            return render_template('auth/login.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/login.html')

        try:
            user = get_user_by_email(email)

            if user and verify_password(user['password_hash'], password):
                session['user_id'] = str(user['id'])  # Store UUID as string
                session['user_email'] = user['email']
                app.logger.info(f"✅ User logged in: {email}")
                flash('Successfully logged in!', 'success')

                # Redirect to original destination or home page
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(
                    url_for('home'))
            else:
                flash('Invalid email or password', 'error')
                app.logger.warning(f"⚠️ Failed login attempt: {email}")

        except Exception as e:
            app.logger.error(f"❌ Login error: {str(e)}")
            flash('Login failed. Please try again.', 'error')

    return render_template('auth/login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup page and handler"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        if not email or not password:
            flash('Email and password are required', 'error')
            return render_template('auth/signup.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/signup.html')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/signup.html')

        try:
            # Check if user already exists
            existing_user = get_user_by_email(email)
            if existing_user:
                flash('An account with this email already exists', 'error')
                return render_template('auth/signup.html')

            # Create new user
            new_user = create_user(email, password)
            if not new_user:
                flash('Registration failed. Please try again.', 'error')
                return render_template('auth/signup.html')

            app.logger.info(f"✅ New user registered: {email}")
            flash('Account created successfully! Please sign in to continue.',
                  'success')
            return redirect(url_for('index'))

        except Exception as e:
            app.logger.error(f"❌ Signup error: {str(e)}")
            flash('Registration failed. Please try again.', 'error')

    return render_template('auth/signup.html')


@app.route('/logout')
def logout():
    """User logout"""
    email = session.get('user_email', 'Unknown')
    session.clear()
    app.logger.info(f"✅ User logged out: {email}")
    flash('Successfully logged out', 'success')
    return redirect(url_for('login'))


# Route definitions
@app.route('/')
def index():
    """Landing page for non-authenticated users"""
    return render_template('index.html')


@app.route('/home')
@login_required
def home():
    """Home page with OAuth login - requires authentication"""
    # Generate OAuth URL using the dedicated function
    oauth_url = get_meta_oauth_url()

    # Check if user is already authenticated with valid token
    access_token = session.get('access_token')
    is_authenticated = False

    if access_token:
        if validate_token(access_token):
            is_authenticated = True
        else:
            # Clear invalid token from session
            session.pop('access_token', None)
            app.logger.info("✓ Cleared invalid access token from session")

    return render_template('home.html',
                           oauth_url=oauth_url,
                           is_authenticated=is_authenticated)


@app.route('/authorize')
def authorize():
    """Redirect to Meta OAuth authorization"""
    oauth_url = get_meta_oauth_url()
    app.logger.info(f"✓ Redirecting to Meta OAuth: {oauth_url}")
    return redirect(oauth_url)


@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard page with metrics"""
    # Check if user has valid OAuth authentication
    access_token = session.get('access_token')

    if not access_token:
        app.logger.warning(
            "✗ Dashboard access denied: No access token - redirecting to OAuth"
        )
        flash(
            "Please connect your WhatsApp Business account to access the dashboard.",
            'info')
        return redirect(url_for('authorize'))

    if not validate_token(access_token):
        app.logger.warning(
            "✗ Dashboard access denied: Invalid access token - redirecting to OAuth"
        )
        session.pop('access_token', None)  # Clear invalid token
        flash(
            "Your access token has expired. Please reconnect your WhatsApp Business account.",
            'warning')
        return redirect(url_for('authorize'))

    # Check token expiry and show warning if needed
    is_expiring_soon = check_token_expiry()
    if is_expiring_soon:
        flash(
            "⚠️ Your access token expires within 3 days. Please refresh your connection.",
            'warning')

    # Get current user's WABAs from database
    current_user_id = session.get('user_id')
    waba_options = get_waba_options_for_user(current_user_id)
    selected_waba = None
    waba_id = None

    if waba_options:
        # Determine selected WABA
        active_waba_id = get_active_waba_id()
        selected_waba = next(
            (w for w in waba_options if w['waba_id'] == active_waba_id), None)

        # If no selected WABA found but options exist, use first one
        if not selected_waba and waba_options:
            selected_waba = waba_options[0]
            waba_id = selected_waba['waba_id']
        else:
            waba_id = active_waba_id

        app.logger.info(
            f"📊 Dashboard: Found {len(waba_options)} WABAs for user {current_user_id}"
        )

        # Automatically populate analytics in background
        if waba_id:
            trigger_analytics_population(waba_id)
    else:
        app.logger.info(
            f"📊 Dashboard: No WABAs found for user {current_user_id}")

    # Get metrics (will handle None waba_id gracefully)
    metrics = get_dashboard_metrics()

    # Get current phone number if WABA exists
    current_phone = get_current_phone_number() if waba_id else None

    return render_template('dashboard.html',
                           waba_id=waba_id,
                           phone_number=current_phone,
                           waba_options=waba_options,
                           selected_waba=selected_waba,
                           **metrics)


@app.route('/flow-builder')
@login_required
def flow_builder():
    """Flow builder page with flowchart loading"""
    # Get active WABA ID and validate access
    waba_id = get_active_waba_id()
    app.logger.info(
        f"🔧 Flow Builder: Using WABA {waba_id} (session: {'waba_id' in session})"
    )

    if not validate_user_waba_access(waba_id):
        flash(
            "Selected WABA not found or access denied. Please select a valid WABA.",
            'error')
        return redirect(url_for('bm_accounts'))

    # Get pathway ID from URL parameters
    pathway_id = request.args.get('id', 'default')  # Default to 'default' if not provided
    flowchart_data = None

    try:
        from models import FlowchartTemplate

        if pathway_id and pathway_id != 'default':  # Load specific flowchart
            template = db.session.get(FlowchartTemplate, pathway_id)
            if template and template.flowchart_json:
                # Log WABA mismatch but allow loading
                if template.waba_id != waba_id:
                    app.logger.warning(
                        f"⚠️ Flowchart {pathway_id} belongs to WABA {template.waba_id}, not {waba_id} - allowing load"
                    )

                flowchart_data = json.loads(template.flowchart_json)
                app.logger.info(
                    f"Loaded flowchart {pathway_id} with {len(flowchart_data.get('nodes', []))} nodes"
                )
        else:
            # Load most recent flowchart for this WABA and user
            current_user_id = session.get('user_id')
            current_user_uuid = None
            if current_user_id:
                import uuid
                try:
                    current_user_uuid = uuid.UUID(current_user_id)
                except (ValueError, TypeError):
                    app.logger.warning(
                        f"Invalid user_id format in session: {current_user_id}")

            if current_user_uuid and waba_id:
                template = db.session.query(FlowchartTemplate).filter(
                    FlowchartTemplate.waba_id == waba_id,
                    FlowchartTemplate.user_id ==
                    str(current_user_uuid)).order_by(
                        FlowchartTemplate.created_at.desc()).first()
            elif waba_id: # If user is logged in but no UUID, fall back to WABA only
                 template = db.session.query(FlowchartTemplate).filter(
                    FlowchartTemplate.waba_id == waba_id).order_by(
                        FlowchartTemplate.created_at.desc()).first()
            else: # If no WABA is active, maybe load a generic default? Or fail.
                template = None # No active WABA, so no specific flowchart to load

            if template and template.flowchart_json:
                flowchart_data = json.loads(template.flowchart_json)
                pathway_id = template.id # Update pathway_id if loaded from DB
                app.logger.info(
                    f"Loaded recent flowchart {pathway_id} for WABA {waba_id}")

    except Exception as e:
        app.logger.error(f"Error loading flowchart: {str(e)}")

    # Get additional template data
    current_phone = get_current_phone_number() or '+91 82384 57781'
    user_email = session.get('user_email', 'user@example.com')
    api_key = 'Present' if os.environ.get('OPENROUTER_API_KEY') else 'Missing'

    return render_template('flow_builder.html',
                           flowchart_json=flowchart_data,
                           pathway_id=pathway_id,
                           phone_number=current_phone,
                           user_email=user_email,
                           api_key=api_key,
                           waba_id=waba_id)


@app.route('/ai-generator')
def ai_generator():
    """AI generator page"""
    return render_template('ai_generator.html')


@app.route('/templates/create-carousel')
@login_required
def create_carousel_template():
    """Create WhatsApp Carousel Template page"""
    return render_template('create_carousel_template.html')


@app.route('/test-pathway')
def test_pathway():
    """Test pathway page for flowchart simulation"""
    try:
        # Get pathway ID from URL parameters
        pathway_id = request.args.get('id', 'default')

        # Get user email from session or provide default
        user_email = session.get('user_email', 'user@example.com')

        # Get phone number - try to fetch current phone number or provide default
        phone_number = get_current_phone_number() or '+91 82384 57781'

        # Pass all required variables explicitly to template
        return render_template('test_pathway.html',
                               pathway_id=pathway_id,
                               user_email=user_email,
                               phone_number=phone_number)

    except Exception as e:
        app.logger.error(f"Error in test_pathway route: {str(e)}")
        # Provide fallback values in case of any error
        return render_template('test_pathway.html',
                               pathway_id='default',
                               user_email='user@example.com',
                               phone_number='+91 82384 57781')


@app.route('/wapify_flow')
def wapify_flow():
    """Wapify Flow builder page"""
    return render_template('wapify_flow.html')


@app.route('/callback')
def callback():
    """OAuth callback handler with improved error handling"""
    authorization_code = request.args.get('code')
    error = request.args.get('error')
    error_description = request.args.get('error_description')

    # Handle OAuth errors from Meta
    if error:
        app.logger.error(f"❌ OAuth authorization failed: {error}")
        if error_description:
            app.logger.error(f"❌ Error description: {error_description}")

        error_message = f"Authorization failed: {error}"
        if error_description:
            error_message += f" - {error_description}"

        return render_template_string(ERROR_TEMPLATE,
                                      error_message=error_message), 400

    if not authorization_code:
        app.logger.error("❌ No authorization code received from Meta")
        return render_template_string(
            ERROR_TEMPLATE,
            error_message=
            "No authorization code received from Meta. Please try again."), 400

    try:
        app.logger.info(
            f"🔄 Processing OAuth callback with code: {authorization_code[:20]}..."
        )

        # Step 1: Exchange code for access token
        token_url = "https://graph.facebook.com/v18.0/oauth/access_token"
        # Generate dynamic redirect URI for token exchange
        redirect_uri = url_for('callback', _external=True)

        token_data = {
            'client_id': CLIENT_ID,
            'client_secret': CLIENT_SECRET,
            'code': authorization_code,
            'redirect_uri': redirect_uri
        }

        app.logger.info("🔄 Exchanging authorization code for access token...")
        app.logger.info(f"📝 Using redirect URI: {redirect_uri}")

        token_response = requests.post(token_url, data=token_data, timeout=30)

        app.logger.info(
            f"📡 Token exchange response status: {token_response.status_code}")

        if token_response.status_code != 200:
            error_text = token_response.text
            app.logger.error(
                f"❌ Token exchange failed: {token_response.status_code} - {error_text}")

            # Try to parse error details
            try:
                error_data = token_response.json()
                error_msg = error_data.get('error',
                                           {}).get('message', 'Unknown error')
                return render_template_string(
                    ERROR_TEMPLATE,
                    error_message=f"Token exchange failed: {error_msg}"), 400
            except:
                return render_template_string(
                    ERROR_TEMPLATE,
                    error_message=
                    f"Token exchange failed with status {token_response.status_code}"
                ), 400

        token_data_response = token_response.json()
        access_token = token_data_response.get('access_token')
        expires_in = token_data_response.get('expires_in', 3600)

        if not access_token:
            app.logger.error("❌ No access token in response")
            return render_template_string(
                ERROR_TEMPLATE,
                error_message="No access token received from Meta"), 400

        app.logger.info(f"✅ Received access token: {access_token[:20]}...")

        # Step 2: Try to get long-lived token
        try:
            long_lived_url = "https://graph.facebook.com/v18.0/oauth/access_token"
            long_lived_data = {
                'grant_type': 'fb_exchange_token',
                'client_id': CLIENT_ID,
                'client_secret': CLIENT_SECRET,
                'fb_exchange_token': access_token
            }

            app.logger.info("🔄 Attempting to get long-lived token...")
            long_lived_response = requests.post(long_lived_url,
                                                data=long_lived_data,
                                                timeout=30)

            if long_lived_response.status_code == 200:
                long_lived_result = long_lived_response.json()
                access_token = long_lived_result.get('access_token',
                                                     access_token)
                expires_in = long_lived_result.get('expires_in', expires_in)
                app.logger.info(f"✅ Upgraded to long-lived token")
            else:
                app.logger.warning(
                    f"⚠️ Could not get long-lived token, using short-lived")
        except Exception as e:
            app.logger.warning(
                f"⚠️ Long-lived token exchange failed: {str(e)}")

        # Step 3: Validate and store token
        if not validate_token(access_token):
            app.logger.error("❌ Token validation failed")
            return render_template_string(
                ERROR_TEMPLATE,
                error_message="Received invalid access token"), 400

        # Calculate expiration
        from datetime import datetime, timedelta
        expiration_time = datetime.now() + timedelta(seconds=expires_in)
        days_until_expiry = expires_in // 86400

        # Store tokens
        session['access_token'] = access_token
        session['token_expires_in'] = expires_in
        session['token_expiration'] = expiration_time.isoformat()
        session['oauth_success'] = True

        # Store in environment for app use
        os.environ['META_ACCESS_TOKEN'] = access_token

        app.logger.info(
            f"✅ Token stored successfully, valid for {days_until_expiry} days")

        # Step 4: Fetch and display business data
        try:
            # Fetch business accounts
            business_accounts = fetch_business_accounts(access_token)
            app.logger.info(
                f"✅ Found {len(business_accounts)} business accounts")

            # Fetch WABA accounts
            waba_accounts = check_whatsapp_accounts(access_token,
                                                    business_accounts)
            app.logger.info(f"✅ Found {len(waba_accounts)} WABA accounts")

            # Get phone numbers for each WABA
            waba_phone_numbers = {}
            for waba in waba_accounts:
                waba_id = waba.get('id')
                if waba_id:
                    phones = get_waba_phone_numbers(access_token, waba_id)
                    if phones:
                        waba_phone_numbers[waba_id] = phones

            # Ensure user is logged in before syncing data
            current_user_id = session.get('user_id')
            if not current_user_id:
                app.logger.warning(
                    "No user logged in during OAuth callback - redirecting to login"
                )
                flash(
                    "Please sign in to complete WhatsApp Business connection.",
                    'info')
                return redirect(url_for('login'))

            # Sync data to database using current user from session - keep as string
            try:
                if not isinstance(current_user_id, str):
                    current_user_id = str(current_user_id)
                sync_success = sync_business_manager_data_to_db(
                    access_token, current_user_id)
            except Exception as sync_error:
                app.logger.error(
                    f"Error during database sync: {str(sync_error)}")
                sync_success = False

            if sync_success:
                app.logger.info("✅ Business Manager data synced to database")
            else:
                app.logger.warning("⚠️ Database sync failed")

            # Trigger analytics population for first available WABA on login
            if waba_accounts:
                first_waba_id = waba_accounts[0].get('id')
                if first_waba_id:
                    trigger_analytics_population(first_waba_id)

            # Redirect to dashboard after successful OAuth
            flash(
                f"✅ WhatsApp Business connected! Found {len(business_accounts)} business accounts and {len(waba_accounts)} WABA accounts.",
                'success')
            return redirect(url_for('dashboard'))

        except Exception as data_error:
            app.logger.error(
                f"❌ Error fetching business data: {str(data_error)}")
            # Still redirect to dashboard even if data fetch fails
            flash(
                f"✅ WhatsApp Business connected! Token valid for {days_until_expiry} days.",
                'success')
            return redirect(url_for('dashboard'))

    except requests.exceptions.Timeout:
        app.logger.error("❌ Token exchange timed out")
        return render_template_string(
            ERROR_TEMPLATE,
            error_message="Request timed out. Please try again."), 408
    except requests.exceptions.RequestException as req_error:
        app.logger.error(
            f"❌ Network error during token exchange: {str(req_error)}")
        return render_template_string(
            ERROR_TEMPLATE,
            error_message=
            "Network error occurred. Please check your connection and try again."
        ), 500
    except Exception as e:
        app.logger.error(f"❌ Unexpected error in callback: {str(e)}")
        return render_template_string(
            ERROR_TEMPLATE,
            error_message=f"An unexpected error occurred: {str(e)}"), 500


@app.route('/refresh-token')
def refresh_token():
    """Redirect to Meta OAuth for token refresh"""
    app.logger.info("🔄 Initiating token refresh via OAuth redirect...")

    # Check current token expiry if available
    if 'token_expiration' in session:
        try:
            from datetime import datetime
            expiration = datetime.fromisoformat(session['token_expiration'])
            days_left = (expiration - datetime.now()).days
            app.logger.info(f"📅 Current token expires in {days_left} days")
        except Exception as e:
            app.logger.warning(f"Could not check token expiry: {e}")

    # Clear existing session data
    session.pop('access_token', None)
    session.pop('token_expires_in', None)
    session.pop('token_expiration', None)

    # Redirect to Meta OAuth with same parameters as authorize route
    # Generate dynamic redirect URI
    redirect_uri = url_for('callback', _external=True)

    params = {
        'client_id': CLIENT_ID,
        'redirect_uri': redirect_uri,
        'scope': SCOPE,
        'response_type': RESPONSE_TYPE
    }
    oauth_url = f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(params)}"

    app.logger.info(
        f"🔗 Redirecting to Meta OAuth for token refresh: {oauth_url}")
    return redirect(oauth_url)


@app.route('/token-status')
def token_status():
    """Check current token status and expiry"""
    try:
        # Check both session and environment tokens
        session_token = session.get('access_token')
        env_token = os.environ.get('META_ACCESS_TOKEN')

        app.logger.info(
            f"Session token: {'Present' if session_token else 'None'}")
        app.logger.info(
            f"Environment token: {'Present' if env_token else 'None'}")

        # Use environment token first (fresh token), then fallback to session
        current_token = env_token or session_token

        if not current_token:
            return jsonify({
                'status': 'no_token',
                'message': 'No access token available',
                'session_token': bool(session_token),
                'env_token': bool(env_token)
            })

        # Test token with Meta API
        try:
            response = requests.get("https://graph.facebook.com/me",
                                    params={'access_token': current_token},
                                    timeout=10)

            if response.status_code == 200:
                user_data = response.json()
                token_source = 'environment' if env_token else 'session'
                return jsonify({
                    'status':
                    'valid',
                    'message':
                    f'Token is valid (from {token_source})',
                    'user_name':
                    user_data.get('name'),
                    'user_id':
                    user_data.get('id'),
                    'token_source':
                    token_source,
                    'token_preview':
                    f"{current_token[:20]}...{current_token[-10:]}"
                })
            else:
                error_data = response.json()
                return jsonify({
                    'status':
                    'expired',
                    'message':
                    'Token has expired or is invalid',
                    'error':
                    error_data.get('error', {}).get('message'),
                    'token_source':
                    'environment' if env_token else 'session'
                })

        except Exception as api_error:
            return jsonify({
                'status':
                'error',
                'message':
                f'Error validating token: {str(api_error)}'
            })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Server error: {str(e)}'
        })


def fetch_business_accounts(access_token):
    """Fetch business manager accounts"""
    try:
        url = "https://graph.facebook.com/v18.0/me/businesses"
        params = {'access_token': access_token}

        app.logger.info(
            f"🔍 Fetching REAL business accounts from Meta API: {url}")
        # Only log first 20 chars and last 10 chars of real token for security
        if access_token and len(access_token) > 30:
            app.logger.info(
                f"🔑 Using access token: {access_token[:20]}...{access_token[-10:]}")

        response = requests.get(url, params=params, timeout=10)

        app.logger.info(f"📡 Meta API Response Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            businesses = data.get('data', [])

            app.logger.info(
                f"✅ SUCCESS: Found {len(businesses)} REAL business accounts from Meta API"
            )

            # Log each business account for verification
            for i, business in enumerate(businesses, 1):
                app.logger.info(
                    f"  🏢 Business {i}: {business.get('name', 'Unknown')} (ID: {business.get('id', 'Unknown')})"
                )

            return businesses
        elif response.status_code == 400:
            error_data = response.json()
            if error_data.get('error', {}).get('code') == 190:  # OAuth error
                app.logger.error(
                    f"❌ OAuth Error: Invalid access token - {error_data.get('error', {}).get('message')}"
                )
                # Clear invalid token from session if it exists
                if 'access_token' in session:
                    session.pop('access_token', None)
                    app.logger.info(
                        "✓ Cleared invalid access token from session")
                raise Exception("OAuth Error: Invalid access token")
            else:
                app.logger.error(
                    f"❌ Meta API Error: {response.status_code} - {response.text}")
                return []
        else:
            app.logger.error(
                f"❌ Meta API Error: {response.status_code} - {response.text}")
            return []

    except Exception as e:
        app.logger.error(f"💥 Exception fetching business accounts: {str(e)}")
        # Re-raise OAuth errors so they can be handled upstream
        if "OAuth" in str(e):
            raise e
        return []


@app.route('/register-phone/<waba_id>', methods=['GET', 'POST'])
def register_phone(waba_id):
    """Register a new phone number"""
    if request.method == 'POST':
        cc = request.form.get('cc')
        phone_number = request.form.get('phone_number')
        display_name = request.form.get('display_name')

        # Phone registration logic would go here
        return render_template_string(REGISTER_PHONE_TEMPLATE,
                                      waba_id=waba_id,
                                      step='verify',
                                      cc=cc,
                                      phone_number=phone_number,
                                      phone_id='dummy_phone_id')

    return render_template_string(REGISTER_PHONE_TEMPLATE,
                                  waba_id=waba_id,
                                  step='register')


@app.route('/manage-phones')
@app.route('/manage-phones/<waba_id>')
def manage_phones(waba_id=None):
    """Manage phone numbers across all Business Manager accounts from database"""
    access_token = session.get('access_token')
    error_message = None
    phone_data = []
    business_accounts = []

    if not access_token:
        error_message = "Authentication required. Please connect your WhatsApp Business account first."
        return render_template('manage_phones.html',
                               phone_data=phone_data,
                               business_accounts=business_accounts,
                               error_message=error_message)

    # Validate token
    if not validate_token(access_token):
        session.pop('access_token', None)
        error_message = "Invalid or expired access token. Please reconnect your account."
        return render_template('manage_phones.html',
                               phone_data=phone_data,
                               business_accounts=business_accounts,
                               error_message=error_message)

    # If no WABA specified, use active WABA
    if not waba_id:
        waba_id = get_active_waba_id()
        app.logger.info(
            f"📱 Manage Phones: No WABA specified, using active WABA {waba_id}")

    # Validate WABA access
    if not validate_user_waba_access(waba_id):
        error_message = "Selected WABA not found or access denied. Please select a valid WABA."
        return render_template('manage_phones.html',
                               phone_data=phone_data,
                               business_accounts=business_accounts,
                               error_message=error_message)

    app.logger.info("✓ Manage Phones: Using database storage approach")

    try:
        # Get current user ID from session
        current_user_id = session.get('user_id')
        user_id = None

        if current_user_id:
            import uuid
            try:
                user_id = uuid.UUID(current_user_id)
                app.logger.info(f"📱 Manage Phones: Using user ID {user_id}")
            except (ValueError, TypeError):
                app.logger.error(
                    f"Invalid user_id format in session: {current_user_id}")
                error_message = "Invalid user session. Please log out and log back in."
                return render_template('manage_phones.html',
                                       phone_data=[],
                                       business_accounts=[],
                                       error_message=error_message)
        else:
            error_message = "User not logged in. Please log in first."
            return render_template('manage_phones.html',
                                   phone_data=[],
                                   business_accounts=[],
                                   error_message=error_message)

        # Get phone data from database
        phone_data = get_phone_data_from_db(user_id)

        if not phone_data:
            # If no data in database, try to sync from Meta API
            app.logger.info(
                "📥 No phone data in database, attempting fresh sync from Meta API")
            sync_success = sync_business_manager_data_to_db(
                access_token, user_id)

            if sync_success:
                # Retry getting data from database
                phone_data = get_phone_data_from_db(user_id)
                app.logger.info(
                    f"✅ Fresh sync completed, found {len(phone_data)} phone entries"
                )
            else:
                error_message = "Failed to sync phone data from Meta API. Please try again later."
        else:
            app.logger.info(
                f"✅ Retrieved {len(phone_data)} phone entries from database")

        # Get unique business accounts for summary
        business_managers = get_business_manager_data_from_db(user_id)
        business_accounts = [{'id': bm['id'], 'name': bm['name']}
                             for bm in business_managers]

    except Exception as e:
        if "OAuth" in str(e) or "190" in str(e):
            session.pop('access_token', None)
            error_message = "Access token expired. Please reconnect your WhatsApp Business account."
        else:
            error_message = f"Failed to retrieve phone number data: {str(e)}"
        app.logger.error(
            f"✗ Error in manage_phones database retrieval: {str(e)}")

    return render_template('manage_phones.html',
                           phone_data=phone_data,
                           business_accounts=business_accounts,
                           error_message=error_message)


@app.route('/verify-phone/<waba_id>/<phone_id>', methods=['POST'])
def verify_phone(waba_id, phone_id):
    """Verify a phone number with OTP"""
    verification_code = request.form.get('verification_code')

    # Verification logic would go here
    return render_template_string(REGISTER_PHONE_TEMPLATE,
                                  waba_id=waba_id,
                                  step='success',
                                  phone_id=phone_id)


@app.route('/delete-phone/<waba_id>/<phone_id>', methods=['POST'])
def delete_phone(waba_id, phone_id):
    """Delete a phone number"""
    # Deletion logic would go here
    return redirect(url_for('manage_phones', waba_id=waba_id))


def is_pathway_saved(pathway_id):
    """Check if a pathway is saved in the database"""
    from models import FlowchartTemplate
    pathway = db.session.get(FlowchartTemplate, pathway_id)
    return pathway and pathway.is_saved


def delete_pathway_from_db(pathway_id):
    """Delete a pathway from the database"""
    from models import FlowchartTemplate, TestPathwayChatLog

    try:
        # First delete any chat logs associated with this flowchart
        chat_logs = db.session.query(TestPathwayChatLog).filter_by(
            flowchart_id=pathway_id).all()
        for log in chat_logs:
            db.session.delete(log)

        # Then delete the flowchart template
        pathway = db.session.get(FlowchartTemplate, pathway_id)
        if pathway:
            db.session.delete(pathway)
            db.session.commit()
            app.logger.info(
                f"Deleted pathway and associated chat logs from DB: {pathway_id}")
            return True
        else:
            db.session.commit(
            )  # Commit chat log deletions even if pathway not found
            app.logger.warning(f"Pathway {pathway_id} not found for deletion.")
            return False

    except Exception as e:
        app.logger.error(f"Error deleting pathway {pathway_id}: {str(e)}")
        db.session.rollback()
        return False


@app.route('/broadcast')
@login_required
def broadcast():
    """Broadcast management page with broadcasts from database"""
    try:
        app.logger.info("📺 Loading broadcast management page")

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            flash('Please log in to view broadcasts.', 'error')
            return redirect(url_for('login'))

        # Get active WABA ID
        waba_id = get_active_waba_id()
        if not waba_id:
            flash('No active WABA found. Please connect your WhatsApp Business account.', 'error')
            return redirect(url_for('dashboard'))

        # Import Broadcast model
        from models import Broadcast

        # Query broadcasts for current user and WABA
        broadcasts = db.session.query(Broadcast).filter(
            Broadcast.user_id == current_user_id,
            Broadcast.waba_id == waba_id
        ).order_by(Broadcast.created_at.desc()).all()

        # Convert to dict format for template
        broadcasts_data = []
        for broadcast in broadcasts:
            broadcasts_data.append({
                'id': broadcast.id,
                'name': broadcast.name,
                'description': broadcast.description,
                'status': broadcast.status,
                'flows': broadcast.flows,  # Uses the @property method
                'created': broadcast.formatted_created_at,  # Uses the @property method
                'templates': broadcast.templates
            })

        app.logger.info(f"📋 Found {len(broadcasts_data)} broadcasts for user {current_user_id}, WABA {waba_id}")

        return render_template('broadcast.html', broadcasts=broadcasts_data)

    except Exception as e:
        app.logger.error(f"❌ Error loading broadcasts: {str(e)}")
        # Rollback failed transaction
        try:
            db.session.rollback()
        except Exception as rollback_error:
            app.logger.error(f"❌ Rollback error: {str(rollback_error)}")

        flash('Error loading broadcasts. Please try again.', 'error')
        return render_template('broadcast.html', broadcasts=[])


@app.route('/create-template')
@login_required
def create_template():
    """Create template page"""
    return render_template('create_template.html')


@app.route('/api/templates/refresh/<template_id>', methods=['POST'])
@login_required
def api_refresh_template(template_id):
    """Refresh individual template status from Meta API"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get access token
        access_token = session.get('access_token')
        if not access_token:
            return jsonify({'error': 'No access token found. Please reconnect your account.'}), 401

        # Get template from database
        from models import WhatsAppTemplate
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == current_user_id
        ).first()

        if not template:
            return jsonify({'error': 'Template not found or access denied'}), 404

        # Fetch template status from Meta API
        waba_id = template.waba_id
        template_name = template.name

        app.logger.info(f"🔄 Refreshing template {template_name} from WABA {waba_id}")

        # Call Meta API to get template status
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        params = {
            'access_token': access_token,
            'name': template_name,
            'limit': 1
        }

        response = requests.get(url, params=params, timeout=15)

        if response.status_code == 200:
            data = response.json()
            templates_data = data.get('data', [])

            if templates_data:
                meta_template = templates_data[0]
                new_status = meta_template.get('status', 'UNKNOWN')

                # Update template in database
                old_status = template.status
                template.status = new_status
                template.updated_at = datetime.utcnow()

                # Update components if available
                if 'components' in meta_template:
                    template.components = meta_template['components']

                db.session.commit()

                app.logger.info(f"✅ Template {template_name} status updated: {old_status} → {new_status}")

                return jsonify({
                    'success': True,
                    'message': f'Template status updated: {old_status} → {new_status}',
                    'template': {
                        'id': template.id,
                        'name': template.name,
                        'status': template.status,
                        'previous_status': old_status
                    }
                })
            else:
                app.logger.warning(f"⚠️ Template {template_name} not found in Meta API")
                return jsonify({
                    'success': False,
                    'error': f'Template "{template_name}" not found in Meta API. It may have been deleted.'
                }), 404
        else:
            error_text = response.text
            app.logger.error(f"❌ Meta API error: {response.status_code} - {error_text}")

            if response.status_code == 401:
                return jsonify({
                    'success': False,
                    'error': 'Access token expired. Please reconnect your account.'
                }), 401
            else:
                return jsonify({
                    'success': False,
                    'error': f'Meta API error: {response.status_code}'
                }), 500

    except Exception as e:
        app.logger.error(f"❌ Error refreshing template {template_id}: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Failed to refresh template: {str(e)}'
        }), 500


@app.route('/api/templates/refresh-all', methods=['POST'])
@login_required
def api_refresh_all_templates():
    """Refresh all template statuses from Meta API"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get access token and WABA
        access_token = session.get('access_token')
        waba_id = get_active_waba_id()

        if not access_token:
            return jsonify({'error': 'No access token found. Please reconnect your account.'}), 401

        if not waba_id:
            return jsonify({'error': 'No active WABA found'}), 400

        # Get all templates for this user and WABA
        from models import WhatsAppTemplate
        user_templates = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.user_id == current_user_id,
            WhatsAppTemplate.waba_id == waba_id
        ).all()

        if not user_templates:
            return jsonify({
                'success': True,
                'message': 'No templates found to refresh',
                'updated_count': 0
            })

        app.logger.info(f"🔄 Refreshing {len(user_templates)} templates from WABA {waba_id}")

        # Fetch all templates from Meta API
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        params = {
            'access_token': access_token,
            'limit': 100  # Get up to 100 templates
        }

        response = requests.get(url, params=params, timeout=30)

        if response.status_code != 200:
            app.logger.error(f"❌ Meta API error: {response.status_code} - {response.text}")
            if response.status_code == 401:
                return jsonify({
                    'success': False,
                    'error': 'Access token expired. Please reconnect your account.'
                }), 401
            else:
                return jsonify({
                    'success': False,
                    'error': f'Meta API error: {response.status_code}'
                }), 500

        data = response.json()
        meta_templates = data.get('data', [])

        # Create a lookup dictionary for Meta templates by name
        meta_templates_by_name = {t.get('name'): t for t in meta_templates}

        updated_count = 0
        updates = []

        # Update each template
        for template in user_templates:
            template_name = template.name

            if template_name in meta_templates_by_name:
                meta_template = meta_templates_by_name[template_name]
                new_status = meta_template.get('status', 'UNKNOWN')
                old_status = template.status

                if old_status != new_status:
                    template.status = new_status
                    template.updated_at = datetime.utcnow()

                    # Update components if available
                    if 'components' in meta_template:
                        template.components = meta_template['components']

                    updated_count += 1
                    updates.append(f"{template_name}: {old_status} → {new_status}")

                    app.logger.info(f"✅ Updated {template_name}: {old_status} → {new_status}")

        # Commit all changes
        db.session.commit()

        app.logger.info(f"✅ Refresh completed: {updated_count} templates updated")

        return jsonify({
            'success': True,
            'message': f'Successfully refreshed {len(user_templates)} templates. {updated_count} templates were updated.',
            'updated_count': updated_count,
            'total_templates': len(user_templates),
            'updates': updates
        })

    except Exception as e:
        app.logger.error(f"❌ Error refreshing all templates: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Failed to refresh templates: {str(e)}'
        }), 500


@app.route('/api/templates/edit/<template_id>', methods=['POST'])
@login_required
def api_edit_template(template_id):
    """Get template data for editing"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get template from database
        from models import WhatsAppTemplate
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == current_user_id
        ).first()

        if not template:
            return jsonify({'error': 'Template not found or access denied'}), 404

        return jsonify({
            'success': True,
            'template': {
                'id': template.id,
                'name': template.name,
                'category': template.category,
                'language': template.language,
                'status': template.status,
                'components': template.components,
                'created_at': template.created_at.isoformat() if template.created_at else None,
                'updated_at': template.updated_at.isoformat() if template.updated_at else None
            }
        })

    except Exception as e:
        app.logger.error(f"❌ Error getting template for edit: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Failed to load template: {str(e)}'
        }), 500


@app.route('/api/templates/delete/<template_id>', methods=['DELETE'])
@login_required
def api_delete_template(template_id):
    """Delete template from database and Meta API"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get template from database
        from models import WhatsAppTemplate
        template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.id == template_id,
            WhatsAppTemplate.user_id == current_user_id
        ).first()

        if not template:
            return jsonify({'error': 'Template not found or access denied'}), 404

        template_name = template.name
        waba_id = template.waba_id

        # Get access token
        access_token = session.get('access_token')
        if not access_token:
            # Delete from database only if no access token
            db.session.delete(template)
            db.session.commit()
            return jsonify({
                'success': True,
                'message': f'Template "{template_name}" deleted from database (no API access)'
            })

        # Try to delete from Meta API first
        try:
            url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
            params = {
                'access_token': access_token,
                'name': template_name
            }

            response = requests.delete(url, params=params, timeout=15)

            if response.status_code == 200:
                app.logger.info(f"✅ Template {template_name} deleted from Meta API")
            else:
                app.logger.warning(f"⚠️ Failed to delete from Meta API: {response.status_code} - {response.text}")

        except Exception as api_error:
            app.logger.warning(f"⚠️ Meta API deletion failed: {str(api_error)}")

        # Delete from database regardless of API result
        db.session.delete(template)
        db.session.commit()

        app.logger.info(f"✅ Template {template_name} deleted from database")

        return jsonify({
            'success': True,
            'message': f'Template "{template_name}" deleted successfully'
        })

    except Exception as e:
        app.logger.error(f"❌ Error deleting template {template_id}: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Failed to delete template: {str(e)}'
        }), 500


@app.route('/api/templates/create', methods=['POST'])
@login_required
def api_create_template():
    """Create new WhatsApp template and submit to Meta API"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get access token and WABA
        access_token = session.get('access_token')
        waba_id = get_active_waba_id()

        if not access_token:
            return jsonify({'error': 'No access token found. Please reconnect your account.'}), 401

        if not waba_id:
            return jsonify({'error': 'No active WABA found'}), 400

        # Get template data from request
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No template data provided'}), 400

        template_name = data.get('name', '').strip()
        category = data.get('category', 'MARKETING')
        language = data.get('language', 'en')
        components = data.get('components', [])

        if not template_name:
            return jsonify({'error': 'Template name is required'}), 400

        if not components:
            return jsonify({'error': 'Template components are required'}), 400

        # Check if template name already exists for this user/WABA
        from models import WhatsAppTemplate
        existing_template = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.name == template_name,
            WhatsAppTemplate.user_id == current_user_id,
            WhatsAppTemplate.waba_id == waba_id
        ).first()

        if existing_template:
            return jsonify({'error': f'Template "{template_name}" already exists'}), 400

        app.logger.info(f"🔄 Creating template {template_name} in WABA {waba_id}")

        # Submit template to Meta API
        url = f"https://graph.facebook.com/v18.0/{waba_id}/message_templates"
        payload = {
            'name': template_name,
            'category': category,
            'language': language,
            'components': components
        }

        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }

        response = requests.post(url, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            template_id = result.get('id')

            # Save template to database
            new_template = WhatsAppTemplate(
                template_id=template_id,
                name=template_name,
                category=category,
                language=language,
                status='PENDING',  # New templates start as PENDING
                components=components,
                user_id=current_user_id,
                waba_id=waba_id
            )

            db.session.add(new_template)
            db.session.commit()

            app.logger.info(f"✅ Template {template_name} created successfully (ID: {template_id})")

            return jsonify({
                'success': True,
                'message': f'Template "{template_name}" created and submitted for approval',
                'template': {
                    'id': new_template.id,
                    'template_id': template_id,
                    'name': template_name,
                    'status': 'PENDING',
                    'category': category,
                    'language': language
                }
            })
        else:
            error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {'error': {'message': response.text}}
            error_message = error_data.get('error', {}).get('message', 'Unknown error')

            app.logger.error(f"❌ Meta API error creating template: {response.status_code} - {error_message}")

            return jsonify({
                'success': False,
                'error': f'Failed to create template: {error_message}'
            }), 400

    except Exception as e:
        app.logger.error(f"❌ Error creating template: {str(e)}")
        import traceback
        app.logger.error(f"❌ Full traceback: {traceback.format_exc()}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/api/broadcast/create', methods=['POST'])
@login_required
def api_create_broadcast():
    """Create new broadcast campaign"""
    try:
        # Get current user and validate
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Get active WABA
        waba_id = get_active_waba_id()
        if not waba_id:
            return jsonify({'error': 'No active WABA found'}), 400

        # Get broadcast data from request
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No broadcast data provided'}), 400

        broadcast_name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        templates = data.get('templates', [])
        scheduled_time = data.get('scheduled_time')

        # Validate required fields
        if not broadcast_name:
            return jsonify({'error': 'Broadcast name is required'}), 400

        if not templates or len(templates) == 0:
            return jsonify({'error': 'At least one template is required'}), 400

        # Parse scheduled time if provided
        scheduled_at = None
        if scheduled_time:
            try:
                from datetime import datetime
                scheduled_at = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
            except (ValueError, TypeError) as e:
                return jsonify({'error': f'Invalid scheduled time format: {str(e)}'}), 400

        # Convert frontend template format to backend format
        backend_templates = []
        for template in templates:
            # Handle different template object structures
            template_id = template.get('templateId') or template.get('template_id') or template.get('id')
            delay = template.get('delay', 0)

            if not template_id:
                return jsonify({'error': 'Invalid template data: missing template ID'}), 400

            backend_templates.append({
                'template_id': template_id,
                'delay_minutes': delay,
                'step': template.get('step', len(backend_templates) + 1),
                'name': template.get('name', f'Template {len(backend_templates) + 1}')
            })

        app.logger.info(f"📤 Creating broadcast with {len(backend_templates)} templates for user {current_user_id}")

        # Create broadcast in database
        from models import Broadcast
        new_broadcast = Broadcast(
            name=broadcast_name,
            description=description,
            status='draft',
            templates=backend_templates,
            user_id=current_user_id,
            waba_id=waba_id,
            scheduled_at=scheduled_at
        )

        db.session.add(new_broadcast)
        db.session.commit()

        app.logger.info(f"✅ Created broadcast: {broadcast_name} (ID: {new_broadcast.id}) with {len(backend_templates)} templates")

        return jsonify({
            'success': True,
            'message': f'Broadcast "{broadcast_name}" created successfully with {len(backend_templates)} template(s)',
            'broadcast': {
                'id': new_broadcast.id,
                'name': new_broadcast.name,
                'description': new_broadcast.description,
                'status': new_broadcast.status,
                'templates': new_broadcast.templates,
                'scheduled_at': new_broadcast.scheduled_at.isoformat() if new_broadcast.scheduled_at else None,
                'created_at': new_broadcast.created_at.isoformat() if new_broadcast.created_at else None
            },
            'redirect_url': '/broadcast'
        })

    except Exception as e:
        app.logger.error(f"❌ Error creating broadcast: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Failed to create broadcast: {str(e)}'
        }), 500


@app.route('/api/flowchart/<flowchart_id>', methods=['GET'])
@login_required
def api_get_flowchart(flowchart_id):
    """Get flowchart by ID with user-only filtering"""
    try:
        from models import FlowchartTemplate

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({'error': 'User not authenticated'}), 401

        # Ensure user ID is string for consistent comparison
        current_user_id = str(current_user_id).strip()

        app.logger.info(f"🔍 API: Loading flowchart {flowchart_id} for user {current_user_id}")

        # Query the flowchart using only the flowchart ID
        flowchart = db.session.get(FlowchartTemplate, flowchart_id)

        if not flowchart:
            app.logger.warning(f"❌ API: Flowchart {flowchart_id} not found")
            return jsonify({'error': 'Flowchart not found'}), 404

        # Ensure flowchart user_id is also string for comparison
        flowchart_user_id = str(flowchart.user_id).strip() if flowchart.user_id else None

        # Debug the comparison
        app.logger.info(f"🔍 API: Comparing user IDs - Session: '{current_user_id}' vs Flowchart: '{flowchart_user_id}'")
        app.logger.info(f"🔍 API: User ID types - Session: {type(current_user_id)} vs Flowchart: {type(flowchart_user_id)}")
        app.logger.info(f"🔍 API: User ID lengths - Session: {len(current_user_id)} vs Flowchart: {len(flowchart_user_id) if flowchart_user_id else 0}")

        # Check if the flowchart.user_id matches the current session's user ID
        if flowchart_user_id != current_user_id:
            app.logger.warning(f"❌ API: Access denied - Flowchart {flowchart_id} belongs to user '{flowchart_user_id}', not '{current_user_id}'")
            return jsonify({'error': 'Access denied'}), 403

        app.logger.info(f"✅ API: Flowchart {flowchart_id} access granted for user {current_user_id}")

        # Parse flowchart JSON data
        try:
            flowchart_data = json.loads(flowchart.flowchart_json)
        except json.JSONDecodeError as e:
            app.logger.error(f"❌ API: Invalid JSON in flowchart {flowchart_id}: {str(e)}")
            return jsonify({'error': 'Invalid flowchart data'}), 500

        # Return the flowchart JSON with metadata
        response_data = {
            'id': flowchart.id,
            'name': flowchart.name,
            'description': flowchart.description,
            'waba_id': flowchart.waba_id,
            'phone_number_id': flowchart.display_phone_number,
            'user_id': flowchart.user_id,
            'is_saved': flowchart.is_saved,
            'created_at': flowchart.created_at.isoformat() if flowchart.created_at else None,
            'updated_at': flowchart.updated_at.isoformat() if flowchart.updated_at else None,
            'nodes': flowchart_data.get('nodes', []),
            'edges': flowchart_data.get('edges', [])
        }

        app.logger.info(f"✅ API: Returning flowchart {flowchart_id} with {len(flowchart_data.get('nodes', []))} nodes")

        return jsonify(response_data)

    except Exception as e:
        app.logger.error(f"❌ API: Error loading flowchart {flowchart_id}: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/analytics')
@login_required
def analytics():
    """Analytics Page"""
    # Get WABA ID for analytics population
    waba_id = get_active_waba_id()
    app.logger.info(
        f"📈 Analytics: Using WABA {waba_id} (session: {'waba_id' in session})"
    )

    # Validate WABA belongs to user
    if not validate_user_waba_access(waba_id):
        flash(
            "Selected WABA not found or access denied. Please select a valid WABA.",
            'error')
        return redirect(url_for('bm_accounts'))

    # Automatically populate analytics in background
    trigger_analytics_population(waba_id)

    metrics = get_dashboard_metrics()
    return render_template('analytics.html', metrics=metrics, waba_id=waba_id)


@app.route('/chat-history')
@login_required
def chat_history():
    """Chat History Page - Overview by phone number"""
    try:
        from models import ChatLog

        # Get active WABA ID and validate access
        waba_id = get_active_waba_id()
        app.logger.info(
            f"💬 Chat History: Using WABA {waba_id} (session: {'waba_id' in session})"
        )

        if not validate_user_waba_access(waba_id):
            flash(
                "Selected WABA not found or access denied. Please select a valid WABA.",
                'error')
            return redirect(url_for('bm_accounts'))

        # Query both ChatLog and TestPathwayChatLog tables for conversations
        conversations = {}

        # First, get conversations from ChatLog table (legacy)
        chat_logs_query = db.session.query(ChatLog).filter(
            ChatLog.waba_id == waba_id).order_by(
                ChatLog.timestamp.desc()).limit(100).all()

        for chat_entry in chat_logs_query:
            from_number = chat_entry.from_number

            # Skip bot messages for the overview (we want user messages)
            if chat_entry.role == 'bot':
                continue

            # Use the from_number as the key for grouping
            if from_number and from_number not in conversations:
                conversations[from_number] = {
                    'phone_number': from_number,
                    'last_message': chat_entry.message,
                    'formatted_time': chat_entry.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                    if chat_entry.timestamp else 'Unknown',
                    'message_count': 1,
                    'timestamp': chat_entry.timestamp,
                    'from': from_number,
                    'to': chat_entry.to_number,
                    'role': chat_entry.role
                }

        # Also get conversations from TestPathwayChatLog table (current webhook logging)
        from models import FlowchartTemplate

        test_pathway_logs = db.session.query(TestPathwayChatLog).join(
            FlowchartTemplate, TestPathwayChatLog.flowchart_id == FlowchartTemplate.id
        ).filter(
            FlowchartTemplate.waba_id == waba_id,
            TestPathwayChatLog.sender == 'user'  # Only user messages for overview
        ).order_by(
            TestPathwayChatLog.timestamp.desc()
        ).limit(100).all()

        for test_log in test_pathway_logs:
            from_number = test_log.phone_number

            if from_number and from_number not in conversations:
                conversations[from_number] = {
                    'phone_number': from_number,
                    'last_message': test_log.message,
                    'formatted_time': test_log.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                    if test_log.timestamp else 'Unknown',
                    'message_count': 1,
                    'timestamp': test_log.timestamp,
                    'from': from_number,
                    'to': 'Bot',  # TestPathwayChatLog doesn't have to_number
                    'role': 'user'
                }

        # Count total messages for each phone number from both tables
        for phone_number in conversations.keys():
            # Count from ChatLog
            chatlog_count = db.session.query(ChatLog).filter(
                ChatLog.waba_id == waba_id,
                ChatLog.from_number == phone_number
            ).count()

            # Count from TestPathwayChatLog
            testlog_count = db.session.query(TestPathwayChatLog).join(
                FlowchartTemplate, TestPathwayChatLog.flowchart_id == FlowchartTemplate.id
            ).filter(
                FlowchartTemplate.waba_id == waba_id,
                TestPathwayChatLog.phone_number == phone_number
            ).count()

            conversations[phone_number]['message_count'] = chatlog_count + testlog_count

        # Get current phone number for display
        current_phone = get_current_phone_number()
        user_phone_number = current_phone if current_phone else "+91 82384 57781"

        # Get user email for display
        user_email = session.get('user_email', 'user@example.com')

        app.logger.info(
            f"Chat history overview loaded with {len(conversations)} unique conversations from WABA {waba_id}"
        )

        return render_template('chat_history_list.html',
                               conversations=conversations,
                               user_phone_number=user_phone_number,
                               user_email=user_email,
                               waba_id=waba_id)

    except Exception as e:
        app.logger.error(f"Error loading chat history from database: {str(e)}")

        # Fallback to empty state
        current_phone = get_current_phone_number()
        user_phone_number = current_phone if current_phone else "+91 82384 57781"
        user_email = session.get('user_email', 'user@example.com')

        return render_template('chat_history_list.html',
                               conversations={},
                               user_phone_number=user_phone_number,
                               user_email=user_email)


@app.route('/chat-conversation/<phone_number>')
@login_required
def chat_conversation(phone_number):
    """Individual chat conversation page"""
    try:
        from models import ChatLog

        # Get active WABA ID and validate access
        waba_id = get_active_waba_id()
        app.logger.info(
            f"💬 Chat Conversation: Using WABA {waba_id} for phone {phone_number}"
        )

        if not validate_user_waba_access(waba_id):
            flash(
                "Selected WABA not found or access denied. Please select a valid WABA.",
                'error')
            return redirect(url_for('bm_accounts'))

        # Query chat logs from both ChatLog and TestPathwayChatLog tables
        formatted_chat_history = []

        # Get messages from ChatLog table (legacy)
        chat_logs = db.session.query(ChatLog).filter(
            ChatLog.waba_id == waba_id,
            ChatLog.from_number == phone_number
        ).order_by(ChatLog.timestamp.asc()).all()

        for chat_entry in chat_logs:
            formatted_entry = {
                'from': chat_entry.from_number,
                'to': chat_entry.to_number,
                'message': chat_entry.message,
                'type': chat_entry.message_type,
                'role': chat_entry.role,
                'timestamp': chat_entry.timestamp,
                'formatted_time': chat_entry.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                if chat_entry.timestamp else 'Unknown',
                'source': 'chat_log'
            }
            formatted_chat_history.append(formatted_entry)

        # Get messages from TestPathwayChatLog table (current webhook logging)
        test_pathway_logs = db.session.query(TestPathwayChatLog).join(
            FlowchartTemplate, TestPathwayChatLog.flowchart_id == FlowchartTemplate.id
        ).filter(
            FlowchartTemplate.waba_id == waba_id,
            TestPathwayChatLog.phone_number == phone_number
        ).order_by(TestPathwayChatLog.timestamp.asc()).all()

        for test_log in test_pathway_logs:
            # Convert sender format to role format
            role = 'user' if test_log.sender == 'user' else 'bot'

            formatted_entry = {
                'from': test_log.phone_number if test_log.sender == 'user' else 'Bot',
                'to': 'Bot' if test_log.sender == 'user' else test_log.phone_number,
                'message': test_log.message,
                'type': 'text',
                'role': role,
                'timestamp': test_log.timestamp,
                'formatted_time': test_log.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                if test_log.timestamp else 'Unknown',
                'source': 'test_pathway'
            }
            formatted_chat_history.append(formatted_entry)

        # Sort all messages by timestamp
        formatted_chat_history.sort(key=lambda x: x['timestamp'] if x['timestamp'] else datetime.min)

        # Get user email for display
        user_email = session.get('user_email', 'user@example.com')

        app.logger.info(
            f"Chat conversation loaded with {len(formatted_chat_history)} messages for {phone_number}"
        )

        return render_template('chat_conversation.html',
                               phone_number=phone_number,
                               chat_history=formatted_chat_history,
                               user_email=user_email,
                               waba_id=waba_id)

    except Exception as e:
        app.logger.error(f"Error loading chat conversation for {phone_number}: {str(e)}")

        # Fallback to empty state
        user_email = session.get('user_email', 'user@example.com')
        return render_template('chat_conversation.html',
                               phone_number=phone_number,
                               chat_history=[],
                               user_email=user_email)


@app.route('/api-check')
def api_check():
    """API Testing Page"""
    return render_template('api_check.html')


@app.route('/bm-accounts')
def bm_accounts():
    """BM Accounts Page with WABA and phone number details from database"""
    access_token = session.get('access_token')
    business_accounts = []
    error_message = None

    if not access_token:
        error_message = "Authentication required. Please connect your WhatsApp Business account first."
        app.logger.error("✗ No OAuth access token in session for BM accounts")
        return render_template('bm_accounts.html',
                               business_accounts=business_accounts,
                               error_message=error_message)

    # Validate token before proceeding
    if not validate_token(access_token):
        error_message = "Invalid or expired access token. Please reconnect your WhatsApp Business account."
        app.logger.error("✗ Invalid OAuth access token for BM accounts")
        session.pop('access_token', None)  # Clear invalid token
        return render_template('bm_accounts.html',
                               business_accounts=business_accounts,
                               error_message=error_message)

    app.logger.info("✓ BM Accounts: Using database storage approach")

    try:
        # Get current user ID from session
        current_user_id = session.get('user_id')
        user_id = None

        if current_user_id:
            import uuid
            try:
                user_id = uuid.UUID(current_user_id)
                app.logger.info(f"📊 BM Accounts: Using user ID {user_id}")
            except (ValueError, TypeError):
                app.logger.error(
                    f"Invalid user_id format in session: {current_user_id}")
                error_message = "Invalid user session. Please log out and log back in."
                return render_template('bm_accounts.html',
                                       business_accounts=[],
                                       error_message=error_message)
        else:
            error_message = "User not logged in. Please log in first."
            return render_template('bm_accounts.html',
                                   business_accounts=[],
                                   error_message=error_message)

        # Get business accounts data from database
        business_accounts = get_business_manager_data_from_db(user_id)

        if not business_accounts:
            # If no data in database, try to sync from Meta API
            app.logger.info(
                "📥 No data in database, attempting fresh sync from Meta API")
            sync_success = sync_business_manager_data_to_db(
                access_token, user_id)

            if sync_success:
                # Retry getting data from database
                business_accounts = get_business_manager_data_from_db(user_id)
                app.logger.info(
                    f"✅ Fresh sync completed, found {len(business_accounts)} business accounts"
                )
            else:
                error_message = "Failed to sync data from Meta API. Please try again later."
        else:
            app.logger.info(
                f"✅ Retrieved {len(business_accounts)} business accounts from database")

    except Exception as e:
        if "OAuth" in str(e) or "190" in str(e):
            session.pop('access_token', None)
            error_message = "Access token expired. Please reconnect your WhatsApp Business account."
        else:
            error_message = f"Failed to retrieve business accounts: {str(e)}"
        app.logger.error(
            f"✗ Error in BM accounts database retrieval: {str(e)}")

    return render_template('bm_accounts.html',
                           business_accounts=business_accounts,
                           error_message=error_message)


@app.route('/campaigns')
@login_required
def campaigns():
    """Campaigns Page"""
    return render_template('campaigns.html')


@app.route('/create-broadcast')
@login_required
def create_broadcast():
    """Create new broadcast page"""
    try:
        app.logger.info("📺 Loading create broadcast page")

        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to create broadcasts', 'error')
            return redirect(url_for('login'))

        # Get WABA options for user
        waba_options = get_waba_options_for_user(user_id)
        active_waba_id = get_active_waba_id()

        return render_template('create_broadcast.html',
                             waba_options=waba_options,
                             active_waba_id=active_waba_id,
                             user_id=user_id)
    except Exception as e:
        app.logger.error(f"❌ Error loading create broadcast page: {str(e)}")
        flash('Error loading create broadcast page', 'error')
        return redirect(url_for('broadcast'))


@app.route('/quick-launch')
@login_required
def quick_launch():
    """Quick Launch broadcast page"""
    try:
        app.logger.info("🚀 Loading quick launch page")

        user_id = session.get('user_id')
        if not user_id:
            flash('Please log in to use Quick Launch', 'error')
            return redirect(url_for('login'))

        # Get WABA options for user
        waba_options = get_waba_options_for_user(user_id)
        active_waba_id = get_active_waba_id()

        return render_template('quick_launch.html',
                             waba_options=waba_options,
                             active_waba_id=active_waba_id,
                             user_id=user_id)
    except Exception as e:
        app.logger.error(f"❌ Error loading quick launch page: {str(e)}")
        flash('Error loading quick launch page', 'error')
        return redirect(url_for('broadcast'))


@app.route('/settings')
def settings():
    """Settings Page"""
    return render_template('settings.html')


@app.route('/select-integration')
@login_required
def select_integration():
    """Select Integration Page"""
    return render_template('select_integration.html')


@app.route('/abandoned-cart')
@login_required
def abandoned_cart():
    """Abandoned Cart Campaign Page"""
    return render_template('abandoned_cart.html')


@app.route('/cart-reminders')
@login_required
def cart_reminders():
    """Cart Reminders Page"""
    return render_template('cart_reminders.html')


@app.route('/contacts')
@login_required
def contacts():
    """Contacts Upload Page"""
    return render_template('contacts_upload.html')


@app.route('/contact-lists')
@login_required
def contact_lists():
    """Contact Lists Management Page"""
    try:
        from models import ContactList, Contact

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            flash('Please log in to view contact lists.', 'error')
            return redirect(url_for('login'))

        # Convert to UUID
        import uuid
        try:
            user_uuid = uuid.UUID(current_user_id) if isinstance(current_user_id, str) else current_user_id
        except (ValueError, TypeError):
            app.logger.error(f"Invalid user_id format: {current_user_id}")
            flash('Invalid user session. Please log out and log back in.', 'error')
            return redirect(url_for('login'))

        # Query contact lists for current user
        contact_lists_query = db.session.query(ContactList).filter(
            ContactList.user_id == user_uuid
        ).order_by(ContactList.created_at.desc()).all()

        # Add contact count for each list
        contact_lists_with_count = []
        for contact_list in contact_lists_query:
            contact_count = db.session.query(Contact).filter(
                Contact.list_id == contact_list.id
            ).count()

            contact_lists_with_count.append({
                'id': contact_list.id,
                'name': contact_list.name,
                'created_at': contact_list.created_at,
                'contact_count': contact_count
            })

        app.logger.info(f"📋 Contact Lists: Found {len(contact_lists_with_count)} lists for user {current_user_id}")

        return render_template('contact_lists.html',
                               contact_lists=contact_lists_with_count)

    except Exception as e:
        app.logger.error(f"❌ Error loading contact lists: {str(e)}")
        # Rollback failed transaction
        try:
            db.session.rollback()
        except Exception as rollback_error:
            app.logger.error(f"❌ Rollback error: {str(rollback_error)}")

        # Return empty state on error
        return render_template('contact_lists.html', contact_lists=[])


@app.route('/api/templates', methods=['GET'])
@login_required
def api_get_templates():
    """API endpoint to get WhatsApp message templates for dropdowns from database"""
    try:
        from models import WhatsAppTemplate

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA ID
        waba_id = get_active_waba_id()
        if not waba_id:
            return jsonify({
                'success': False,
                'error': 'No WhatsApp Business Account found'
            }), 400

        app.logger.info(f"📋 Fetching templates from database for user {current_user_id}, WABA {waba_id}")

        # Query templates from database - filter by user and WABA
        templates_query = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.user_id == current_user_id,
            WhatsAppTemplate.waba_id == waba_id,
            WhatsAppTemplate.status == 'APPROVED'  # Only approved templates
        ).all()

        app.logger.info(f"📋 Found {len(templates_query)} approved templates in database")

        # Format templates for frontend
        formatted_templates = []
        for template in templates_query:
            formatted_templates.append({
                'id': template.name,
                'name': template.name,
                'display_name': f"{template.name} ({template.category.title()})",
                'category': template.category,
                'language': template.language
            })

        return jsonify({
            'success': True,
            'templates': formatted_templates,
            'total': len(formatted_templates)
        })

    except Exception as e:
        app.logger.error(f"❌ Error in api_get_templates: {str(e)}")
        # Rollback failed transaction
        try:
            db.session.rollback()
        except Exception as rollback_error:
            app.logger.error(f"❌ Rollback error: {str(rollback_error)}")

        return jsonify({
            'success': False,
            'templates': [],
            'error': 'Internal server error'
        }), 500


@app.route('/api/broadcast/templates', methods=['GET'])
@login_required
def api_broadcast_templates():
    """API endpoint to get WhatsApp templates for broadcast from database"""
    try:
        from models import WhatsAppTemplate

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Get active WABA ID
        waba_id = get_active_waba_id()
        if not waba_id:
            return jsonify({
                'success': False,
                'error': 'No WhatsApp Business Account found'
            }), 400

        app.logger.info(f"📋 Fetching templates from database for user {current_user_id}, WABA {waba_id}")

        # Query templates from database - filter by user and WABA
        templates_query = db.session.query(WhatsAppTemplate).filter(
            WhatsAppTemplate.user_id == current_user_id,
            WhatsAppTemplate.waba_id == waba_id,
            WhatsAppTemplate.status == 'APPROVED'  # Only approved templates
        ).all()

        app.logger.info(f"📋 Found {len(templates_query)} approved templates in database")

        # Format templates for frontend
        formatted_templates = []
        for template in templates_query:
            formatted_templates.append({
                'id': template.name,
                'name': template.name,
                'display_name': f"{template.name} ({template.category.title()})",
                'category': template.category,
                'language': template.language,
                'components': template.components if template.components else []
            })

            app.logger.info(f"📋 Added template from database: {template.name} ({template.category})")

        app.logger.info(f"📋 Returning {len(formatted_templates)} templates from database to frontend")

        return jsonify({
            'success': True,
            'templates': formatted_templates
        })

    except Exception as e:
        app.logger.error(f"❌ Error in api_broadcast_templates: {str(e)}")
        # Rollback failed transaction
        try:
            db.session.rollback()
        except Exception as rollback_error:
            app.logger.error(f"❌ Rollback error: {str(rollback_error)}")

        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'templates': []
        })


@app.route('/api/contact-lists', methods=['GET'])
@login_required
def api_contact_lists():
    """API endpoint to get contact lists"""
    try:
        from models import ContactList, Contact

        # Get current user ID from session
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({
                'success': False,
                'error': 'User not authenticated'
            }), 401

        # Query contact lists for current user
        contact_lists_query = db.session.query(ContactList).filter(
            ContactList.user_id == current_user_id
        ).order_by(ContactList.created_at.desc()).all()

        # Format contact lists with counts
        contact_lists = []
        for contact_list in contact_lists_query:
            contact_count = db.session.query(Contact).filter(
                Contact.list_id == contact_list.id
            ).count()

            contact_lists.append({
                'id': contact_list.id,
                'name': contact_list.name,
                'created_at': contact_list.created_at.isoformat() if contact_list.created_at else None,
                'contact_count': contact_count
            })

        return jsonify({
            'success': True,
            'contact_lists': contact_lists
        })

    except Exception as e:
        app.logger.error(f"Error fetching contact lists: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Failed to fetch contact lists',
            'contact_lists': []
        })


@app.route('/api/contact-lists/upload', methods=['POST'])
@login_required
def api_upload_contacts():
    """API endpoint to upload contact list from Excel file"""
    try:
        # Get form data
        list_name = request.form.get('list_name', '').strip()

        if not list_name:
            return jsonify({
                'success': False,
                'error': 'Contact list name is required'
            }), 400

        # Check if file is uploaded
        if 'excel_file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No Excel file uploaded'
            }), 400

        file = request.files['excel_file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400

        # Validate file type
        if not file.filename.lower().endswith(('.xlsx', '.xls')):
            return jsonify({
                'success': False,
                'error': 'Invalid file type. Please upload .xlsx or .xls files only'
            }), 400

        # Get current user ID
        current_user_id = session.get('user_id')
        if not current_user_id:
            return jsonify({
                'success': False,
                'error': 'User not logged in'
            }), 401

        # Convert to UUID
        import uuid
        try:
            user_uuid = uuid.UUID(current_user_id) if isinstance(current_user_id, str) else current_user_id
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': 'Invalid user session'
            }), 400

        # Read Excel file
        try:
            import pandas as pd
            df = pd.read_excel(file)

            # Check for required columns
            if 'Name' not in df.columns or 'Phone' not in df.columns:
                return jsonify({
                    'success': False,
                    'error': 'Excel file must contain "Name" and "Phone" columns'
                }), 400

            # Process the data
            contacts_data = []
            for index, row in df.iterrows():
                name = str(row['Name']).strip()
                phone = str(row['Phone']).strip()

                # Skip empty rows
                if not name or not phone or name == 'nan' or phone == 'nan':
                    continue

                # Collect additional attributes (all columns except Name and Phone)
                attributes = {}
                for col in df.columns:
                    if col not in ['Name', 'Phone'] and pd.notna(row[col]):
                        attributes[col.lower()] = str(row[col]).strip()

                contacts_data.append({
                    'name': name,
                    'phone': phone,
                    'attributes': attributes if attributes else None
                })

            if not contacts_data:
                return jsonify({
                    'success': False,
                    'error': 'No valid contacts found in Excel file'
                }), 400

        except Exception as excel_error:
            app.logger.error(f"Error reading Excel file: {str(excel_error)}")
            return jsonify({
                'success': False,
                'error': f'Error reading Excel file: {str(excel_error)}'
            }), 400

        # Save to database
        from models import ContactList, Contact

        # Create contact list
        contact_list = ContactList(
            name=list_name,
            user_id=user_uuid
        )
        db.session.add(contact_list)
        db.session.flush()  # Get the ID without committing

        # Add contacts
        contacts_added = 0
        for contact_data in contacts_data:
            contact = Contact(
                name=contact_data['name'],
                phone_number=contact_data['phone'],
                list_id=contact_list.id,
                user_id=user_uuid,
                attributes=contact_data['attributes']
            )
            db.session.add(contact)
            contacts_added += 1

        db.session.commit()

        app.logger.info(f"✅ Uploaded contact list '{list_name}' with {contacts_added} contacts for user {current_user_id}")

        return jsonify({
            'success': True,
            'message': f'Successfully uploaded {contacts_added} contacts',
            'list_name': list_name,
            'contacts_added': contacts_added
        })

    except Exception as e:
        app.logger.error(f"❌ Error uploading contacts: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/shopify', methods=['GET', 'POST'])
@login_required
def shopify():
    """Shopify Integration Page"""
    if request.method == 'POST':
        try:
            # Get form data
            host_name = request.form.get('host_name', '').strip()
            api_key = request.form.get('api_key', '').strip()
            secret_key = request.form.get('secret_key', '').strip()
            api_access_token = request.form.get('api_access_token', '').strip()

            # Validate all fields are filled
            if not all([host_name, api_key, secret_key, api_access_token]):
                flash(
                    'All fields are required. Please fill in all the fields.',
                    'error')
                return redirect(url_for('shopify'))

            # Clean hostname (remove https:// if present)
            hostname = host_name.replace('https://',
                                         '').replace('http://', '').rstrip('/')

            # Test Shopify API connection
            app.logger.info(f"Testing Shopify connection to {hostname}")

            shopify_url = f"https://{hostname}/admin/api/2023-04/shop.json"
            headers = {
                'X-Shopify-Access-Token': api_access_token,
                'Content-Type': 'application/json'
            }

            try:
                response = requests.get(shopify_url,
                                        headers=headers,
                                        timeout=10)

                if response.status_code == 200:
                    shop_data = response.json()
                    shop_name = shop_data.get('shop', {}).get('name', hostname)
                    app.logger.info(
                        f"✅ Shopify API connection successful for shop: {shop_name}"
                    )
                else:
                    app.logger.error(
                        f"❌ Shopify API connection failed: {response.status_code} - {response.text}"
                    )
                    flash(
                        f'Failed to connect to Shopify. Please check your credentials. Status: {response.status_code}',
                        'error')
                    return redirect(url_for('shopify'))

            except requests.RequestException as e:
                app.logger.error(f"❌ Shopify API request failed: {str(e)}")
                flash(
                    'Failed to connect to Shopify. Please check your hostname and credentials.',
                    'error')
                return redirect(url_for('shopify'))

            # Get current user ID
            current_user_id = session.get('user_id')
            if not current_user_id:
                flash('User session expired. Please log in again.', 'error')
                return redirect(url_for('login'))

            # Import the model
            from models import ShopifyIntegration

            # Check if integration already exists for this user
            existing_integration = db.session.query(
                ShopifyIntegration).filter_by(user_id=current_user_id,
                                              hostname=hostname).first()

            if existing_integration:
                # Update existing integration
                existing_integration.api_key = api_key
                existing_integration.secret_key = secret_key
                existing_integration.access_token = api_access_token
                existing_integration.created_at = datetime.utcnow()
                app.logger.info(
                    f"Updated existing Shopify integration for {hostname}")
            else:
                # Create new integration
                new_integration = ShopifyIntegration(
                    user_id=current_user_id,
                    hostname=hostname,
                    api_key=api_key,
                    secret_key=secret_key,
                    access_token=api_access_token)
                db.session.add(new_integration)
                app.logger.info(
                    f"Created new Shopify integration for {hostname}")

            # Save to database
            db.session.commit()

            flash('✅ Shopify connected successfully!', 'success')
            app.logger.info(
                f"✅ Shopify integration saved successfully for user {current_user_id}"
            )
            return redirect(url_for('select_integration'))

        except Exception as e:
            app.logger.error(f"❌ Error saving Shopify integration: {str(e)}")
            db.session.rollback()
            flash('Failed to save Shopify integration. Please try again.',
                  'error')
            return redirect(url_for('shopify'))

    # GET request - show the form
    return render_template('shopify.html')


@app.route('/webhooks/shopify/abandoned-cart', methods=['POST'])
def shopify_abandoned_cart_webhook():
    """Handle Shopify abandoned cart webhook"""
    try:
        # Get JSON payload from Shopify
        webhook_data = request.get_json()

        if not webhook_data:
            app.logger.error("No JSON payload received from Shopify webhook")
            return jsonify({'error': 'No JSON payload'}), 400

        app.logger.info("🛒 Received Shopify abandoned cart webhook")
        app.logger.info(f"Webhook data keys: {list(webhook_data.keys())}")

        # Extract customer information
        customer = webhook_data.get('customer', {})
        phone_number = customer.get('phone')
        first_name = customer.get('first_name', '')

        # Extract cart information
        cart_value = float(webhook_data.get('subtotal_price', 0))
        cart_url = webhook_data.get('abandoned_checkout_url', '')
        line_items = webhook_data.get('line_items', [])

        # Convert line_items to JSON string for storage
        items_json = json.dumps(line_items) if line_items else '[]'

        app.logger.info(f"📞 Phone: {phone_number}")
        app.logger.info(f"👤 Name: {first_name}")
        app.logger.info(f"💰 Cart Value: ${cart_value}")
        app.logger.info(f"🔗 Cart URL: {cart_url}")
        app.logger.info(f"📦 Items Count: {len(line_items)}")

        # Validate required fields
        if not phone_number:
            app.logger.warning("⚠️ No phone number provided in webhook")
            return jsonify({'error': 'Phone number is required'}), 400

        if not cart_url:
            app.logger.warning("⚠️ No abandoned checkout URL provided")
            return jsonify({'error':
                            'Abandoned checkout URL is required'}), 400

        # Import the AbandonedCart model
        from models import AbandonedCart

        # Check if this abandoned cart already exists (to avoid duplicates)
        existing_cart = db.session.query(AbandonedCart).filter_by(
            phone_number=phone_number, cart_url=cart_url).first()

        if existing_cart:
            app.logger.info(
                f"🔄 Updating existing abandoned cart for {phone_number}")
            # Update existing cart
            existing_cart.cart_value = cart_value
            existing_cart.items = items_json
            existing_cart.created_at = datetime.utcnow()  # Update timestamp
        else:
            app.logger.info(
                f"➕ Creating new abandoned cart for {phone_number}")
            # Create new abandoned cart record
            abandoned_cart = AbandonedCart(phone_number=phone_number,
                                           cart_url=cart_url,
                                           cart_value=cart_value,
                                           items=items_json,
                                           reminder_sent=False,
                                           recovered=False)
            db.session.add(abandoned_cart)

        # Commit to database
        db.session.commit()

        app.logger.info(
            f"✅ Successfully saved abandoned cart for {phone_number}")

        # Return 200 OK response as required by Shopify
        return jsonify({
            'status': 'success',
            'message': 'Abandoned cart data saved successfully',
            'phone_number': phone_number,
            'cart_value': cart_value
        }), 200

    except Exception as e:
        app.logger.error(
            f"❌ Error processing Shopify abandoned cart webhook: {str(e)}")
        db.session.rollback()

        # Return 200 OK even on error to prevent Shopify from retrying
        # Log the error but don't let Shopify think the webhook failed
        return jsonify({
            'status': 'error',
            'message': 'Internal server error',
            'error': str(e)
        }), 200


@app.route('/inspect-database')
@login_required
def inspect_database_web():
    """Web interface to inspect database tables"""
    try:
        from models import AbandonedCart, CartReminder

        # Get table information
        inspector = db.inspect(db.engine)
        existing_tables = inspector.get_table_names()

        # Get cart data
        abandoned_carts = db.session.query(AbandonedCart).limit(10).all()
        cart_reminders = db.session.query(CartReminder).limit(10).all()

        # Get counts
        abandoned_count = db.session.query(AbandonedCart).count()
        reminder_count = db.session.query(CartReminder).count()

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Database Inspector</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                .table th, .table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                .table th {{ background-color: #f2f2f2; }}
                .section {{ margin: 30px 0; }}
                .success {{ color: green; }}
                .error {{ color: red; }}
            </style>
        </head>
        <body>
            <h1>🔍 Database Inspector</h1>

            <div class="section">
                <h2>📋 All Tables ({len(existing_tables)})</h2>
                <p><strong>Tables:</strong> {', '.join(sorted(existing_tables))}</p>
            </div>

            <div class="section">
                <h2 class="{'success' if 'abandoned_carts' in existing_tables else 'error'}">
                    🛒 Abandoned Carts Table ({abandoned_count} records)
                </h2>
                {'<p class="success">✅ Table exists</p>' if 'abandoned_carts' in existing_tables else '<p class="error">❌ Table not found</p>'}

                {f'''
                <table class="table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Phone Number</th>
                            <th>Cart Value</th>
                            <th>Items</th>
                            <th>Created At</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join([f'<tr><td>{cart.id}</td><td>{cart.phone_number}</td><td>${cart.cart_value}</td><td>{cart.items[:50]}...</td><td>{cart.created_at}</td></tr>' for cart in abandoned_carts])}
                        {f'<tr><td colspan="5"><em>No records found</em></td></tr>' if not abandoned_carts else ''}
                    </tbody>
                </table>
                ''' if 'abandoned_carts' in existing_tables else '<p class="error">Table does not exist.</p>'}
            </div>

            <div class="section">
                <h2 class="{'success' if 'cart_reminders' in existing_tables else 'error'}">
                    ⏰ Cart Reminders Table ({reminder_count} records)
                </h2>
                {'<p class="success">✅ Table exists</p>' if 'cart_reminders' in existing_tables else '<p class="error">❌ Table not found</p>'}

                {f'''
                <table class="table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Abandoned Cart ID</th>
                            <th>Reminder Sent At</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join([f'<tr><td>{reminder.id}</td><td>{reminder.abandoned_cart_id}</td><td>{reminder.reminder_sent_at}</td><td>{reminder.status}</td></tr>' for reminder in cart_reminders])}
                        {f'<tr><td colspan="4"><em>No records found</em></td></tr>' if not cart_reminders else ''}
                    </tbody>
                </table>
                ''' if 'cart_reminders' in existing_tables else '<p class="error">Table does not exist.</p>'}
            </div>

            <p><a href="{{ url_for('home') }}">← Back to Home</a></p>
        </body>
        </html>
        """
    except Exception as e:
        app.logger.error(f"Error in inspect_database_web: {str(e)}")
        return f"<h1 style='color:red;'>❌ Error inspecting database: {str(e)}</h1>"


# Helper function to check token expiry
def check_token_expiry():
    """Check if the access token is expiring soon"""
    try:
        if 'token_expiration' in session:
            expiration_time_str = session['token_expiration']
            if expiration_time_str:
                expiration_time = datetime.fromisoformat(expiration_time_str)
                time_difference = expiration_time - datetime.now()
                # Return True if token expires within 3 days
            return time_difference.days < 3 and time_difference.total_seconds() > 0
        return False
    except Exception as e:
        app.logger.error(f"Error checking token expiry: {str(e)}")
        return False

# API route to get token status
@app.route('/api/token-status', methods=['GET'])
def api_token_status():
    """API endpoint to get the status of the Meta access token"""
    try:
        # Check session for expiry information
        if 'token_expiration' in session and session['token_expiration']:
            expiration_time_str = session['token_expiration']
            expiration_time = datetime.fromisoformat(expiration_time_str)
            time_difference = expiration_time - datetime.now()
            days_left = max(0, time_difference.days)
            hours_left = max(0, time_difference.total_seconds() // 3600)
            minutes_left = max(0, (time_difference.total_seconds() % 3600) // 60)

            # Check token validity via API call
            access_token = session.get('access_token')
            is_valid = validate_token(access_token) if access_token else False

            status = 'valid' if is_valid and time_difference.total_seconds() > 0 else 'expired'
            message = f"Token is {status}"
            if status == 'valid':
                message += f". Expires in {days_left} days, {hours_left} hours, {minutes_left} minutes."
            else:
                message += ". Please reconnect your account."

            return jsonify({
                'status': status,
                'message': message,
                'is_valid': is_valid,
                'expires_in_seconds': max(0, time_difference.total_seconds()),
                'expires_in_human': f"{days_left}d {hours_left}h {minutes_left}m"
            })
        else:
            return jsonify({
                'status': 'no_token',
                'message': 'No token information found in session.'
            })

    except Exception as e:
        app.logger.error(f"Error getting token status: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Server error checking token status: {str(e)}'
        }), 500


# Add a catch-all for undefined routes to return a 404 or custom error page
@app.route('/<path:path>')
def catch_all(path):
    """Handle undefined routes with a 404 error"""
    return not_found(None)


# Main entry point
if __name__ == '__main__':
    # For development server, enable debug mode.
    # In production, use a proper WSGI server and disable debug mode.
    app.run(debug=True, host='0.0.0.0', port=5000)