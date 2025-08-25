"""
Shopify Models
Database models for Shopify integration
"""
from app.extensions import db
from datetime import datetime

class ShopifyIntegration(db.Model):
    """Model for Shopify integration configurations"""
    __tablename__ = 'shopify_integrations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey('user_details.id'), nullable=False)
    store_name = db.Column(db.String(255), nullable=False)
    access_token = db.Column(db.Text, nullable=False)
    webhook_secret = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<ShopifyIntegration {self.store_name}>'