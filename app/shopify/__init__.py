"""
Shopify Blueprint
Handles Shopify integration, webhooks, and e-commerce features
"""
from flask import Blueprint

bp = Blueprint('shopify', __name__, url_prefix='/shopify')

from app.shopify import routes