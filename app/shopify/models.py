"""
Shopify Models
Database models for Shopify integration
"""
from app.extensions import db
from datetime import datetime
import uuid
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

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

class AbandonedCart(db.Model):
    """Abandoned cart tracking for recovery campaigns"""
    __tablename__ = 'abandoned_carts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone_number = Column(String(20), nullable=False)
    cart_url = Column(String(500), nullable=False)
    cart_value = Column(db.Float, nullable=False)
    items = Column(Text, nullable=False)  # JSON stored as text
    reminder_sent = Column(Boolean, default=False)
    recovered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Link to user for better tracking - using UUID type to match user_details.id
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=True)
    user = relationship("UserDetails", backref="abandoned_carts")

    def __repr__(self):
        return f'<AbandonedCart {self.id}: {self.phone_number} - ${self.cart_value}>'

class CartReminder(db.Model):
    """Cart reminder templates and scheduling"""
    __tablename__ = 'cart_reminders'

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_name = Column(String(255), nullable=False)
    promo_code = Column(String(100), nullable=True)
    interval_minutes = Column(Integer, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Link to user for multi-tenant support - using UUID type to match user_details.id
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=True)
    user = relationship("UserDetails", backref="cart_reminders")

    def __repr__(self):
        return f'<CartReminder {self.id}: {self.template_name} - {self.interval_minutes}min>'