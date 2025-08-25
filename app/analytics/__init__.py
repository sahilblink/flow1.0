"""
Analytics Blueprint
Handles dashboard, analytics, and reporting
"""
from flask import Blueprint

bp = Blueprint('analytics', __name__)

# Import routes after blueprint creation to avoid circular imports
from app.analytics import routes