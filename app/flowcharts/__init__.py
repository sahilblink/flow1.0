"""
Flowcharts Blueprint
Handles flowchart creation, AI generation, and testing
"""
from flask import Blueprint

bp = Blueprint('flowcharts', __name__)

# Import routes after blueprint creation to avoid circular imports
from app.flowcharts import routes