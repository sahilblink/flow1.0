"""
WhatsApp Blueprint
Handles WhatsApp Business API integration, webhooks, and messaging
"""
from flask import Blueprint

bp = Blueprint('whatsapp', __name__)

# Import routes after blueprint creation to avoid circular imports
from app.whatsapp import routes