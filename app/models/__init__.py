"""
Centralized Models
All database models are defined here to prevent duplicates and ensure consistency
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.extensions import db

# Core User model
class UserDetails(db.Model):
    """Core user details table"""
    __tablename__ = 'user_details'
    __table_args__ = {'extend_existing': True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(Text, nullable=False)
    password_hash = Column(Text, nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    phone_number = Column(String(20))
    status = Column(String(20), nullable=False)
    created_at = Column(DateTime)
    
    # Relationships will be established via backrefs

# WhatsApp Models
class ChatLog(db.Model):
    """Chat message logs"""
    __tablename__ = 'chat_logs'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    from_number = Column(String(20), nullable=False)
    to_number = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    message_type = Column(String(50), default='text')
    role = Column(String(10), nullable=False)  # 'user' or 'bot'
    waba_id = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    webhook_id = Column(String(100))

class BusinessAccount(db.Model):
    """Business account information"""
    __tablename__ = 'business_accounts'
    __table_args__ = {'extend_existing': True}

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="business_accounts")

class UserSession(db.Model):
    """User session tracking for WhatsApp conversations"""
    __tablename__ = 'user_sessions'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    user_email = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    flowchart_id = Column(String(36), ForeignKey('flowchart_templates.id'))
    waba_id = Column(String(100), nullable=True)
    session_start = Column(DateTime, default=datetime.utcnow)
    session_end = Column(DateTime)

    flowchart = relationship("FlowchartTemplate", backref="user_sessions")

class BusinessManagerAccount(db.Model):
    """Business Manager accounts"""
    __tablename__ = 'business_managers'
    __table_args__ = {'extend_existing': True}

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="business_managers")

class WhatsAppBusinessAccount(db.Model):
    """WhatsApp Business Account details"""
    __tablename__ = 'whatsapp_business_accounts'
    __table_args__ = {'extend_existing': True}

    waba_internal_id = Column(Integer, primary_key=True, autoincrement=True)
    waba_id = Column(String(100), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    business_manager_id = Column(String(100), ForeignKey('business_managers.id'))
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    phone_number = Column(String(20), nullable=True)
    phone_number_id = Column(String(100), nullable=True)
    access_token = Column(Text, nullable=True)
    business_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="whatsapp_business_accounts")
    business_manager = relationship("BusinessManagerAccount", backref="whatsapp_business_accounts")

class PhoneNumber(db.Model):
    """Phone numbers associated with WhatsApp Business Accounts"""
    __tablename__ = 'phone_numbers'
    __table_args__ = {'extend_existing': True}

    id = Column(String(100), primary_key=True)
    phone_number_id = Column(String(100), nullable=True)
    display_phone_number = Column(String(20))
    verified_name = Column(String(255))
    status = Column(String(50))
    verification_status = Column(String(50))
    waba_internal_id = Column(Integer, ForeignKey('whatsapp_business_accounts.waba_internal_id'), nullable=True)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

    waba = relationship("WhatsAppBusinessAccount", backref="phone_numbers")
    user = relationship("UserDetails", backref="phone_numbers")

# Flowchart Models
class FlowchartTemplate(db.Model):
    """Flowchart template storage"""
    __tablename__ = 'flowchart_templates'
    __table_args__ = {'extend_existing': True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_email = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    flowchart_json = Column(Text, nullable=False)
    waba_id = Column(String(100), nullable=True)
    display_phone_number = Column(String(20), nullable=True)
    is_saved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("UserDetails", backref="flowchart_templates")

class TestPathwayChatLog(db.Model):
    """Test pathway conversation logs"""
    __tablename__ = 'test_pathway_chat_logs'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    flowchart_id = Column(String(36), ForeignKey('flowchart_templates.id'))
    sender = Column(String(20), nullable=False)  # 'user' or 'assistant'
    message = Column(Text, nullable=False)
    phone_number = Column(String(20))
    node_id = Column(String(100))
    response_type = Column(String(50), default='dynamic')
    timestamp = Column(DateTime, default=datetime.utcnow)

    flowchart = relationship("FlowchartTemplate", backref="test_chat_logs")

# Template and Messaging Models
class WhatsAppTemplate(db.Model):
    """WhatsApp message templates"""
    __tablename__ = 'whatsapp_templates'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, autoincrement=True)  # Fixed: Integer with autoincrement
    template_id = Column(String(100), nullable=False)  # Meta's template ID
    name = Column(String(255), nullable=False)
    category = Column(String(50))
    language = Column(String(10))
    status = Column(String(50))
    waba_id = Column(String(100), nullable=False)  # Remove FK constraint for flexibility
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    components = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("UserDetails", backref="whatsapp_templates")

class Broadcast(db.Model):
    """Broadcast campaigns"""
    __tablename__ = 'broadcasts'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)  # Database shows integer, not string
    name = Column(String(255), nullable=False)
    description = Column(Text)  # Add missing description field
    status = Column(String(50), default='DRAFT')
    templates = Column(Text)  # JSON field for templates (matches db schema)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    waba_id = Column(String(100), nullable=False)  # Remove FK constraint for now
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    scheduled_at = Column(DateTime)
    completed_at = Column(DateTime)

    user = relationship("UserDetails", backref="broadcasts")

class ContactList(db.Model):
    """Contact lists for broadcasts"""
    __tablename__ = 'contact_lists'
    __table_args__ = {'extend_existing': True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="contact_lists")

class Contact(db.Model):
    """Individual contacts within contact lists"""
    __tablename__ = 'contacts'
    __table_args__ = {'extend_existing': True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    list_id = Column(String(36), ForeignKey('contact_lists.id'))
    name = Column(String(255), nullable=False)
    phone_number = Column(String(20), nullable=False)
    email = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

    contact_list = relationship("ContactList", backref="contacts")

class Contact(db.Model):
    """Individual contacts"""
    __tablename__ = 'contacts'
    __table_args__ = {'extend_existing': True}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255))
    phone_number = Column(String(30), nullable=False)  # Increased for global formats
    list_id = Column(String(36), ForeignKey('contact_lists.id'), nullable=True)  # Make nullable for SMS opt-ins
    user_id = Column(String(36), ForeignKey('user_details.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    sms_opt_in = Column(Boolean, default=False, nullable=False)
    sms_opt_in_at = Column(DateTime, nullable=True)
    sms_opt_in_source = Column(String(255), nullable=True)

    user = relationship("UserDetails", backref="contacts")
    contact_list = relationship("ContactList", backref="contacts", foreign_keys=[list_id])

# Analytics and Integration Models
class AnalyticsData(db.Model):
    """Analytics data storage"""
    __tablename__ = 'analytics_data'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    user_id = Column(String(36), ForeignKey('user_details.id'))
    metric_name = Column(String(255), nullable=False)
    metric_value = Column(String(255))
    timestamp = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="analytics_data")

class ShopifyIntegration(db.Model):
    """Shopify integration settings"""
    __tablename__ = 'shopify_integrations'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    user_id = Column(String(36), ForeignKey('user_details.id'))
    store_name = Column(String(255))
    access_token = Column(Text)
    api_key = Column(String(255))
    secret_key = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("UserDetails", backref="shopify_integrations")

class MetaOAuthLink(db.Model):
    """Meta OAuth account linking"""
    __tablename__ = 'meta_oauth_links'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    meta_user_id = Column(String(100), unique=True, nullable=False)
    meta_email = Column(String(255))
    linked_at = Column(DateTime, default=datetime.utcnow)
    last_token_refresh = Column(DateTime)
    
    user = relationship("UserDetails", backref="meta_oauth_links")

# Export all models for easy importing
__all__ = [
    'UserDetails',
    'ChatLog',
    'BusinessAccount', 
    'UserSession',
    'BusinessManagerAccount',
    'WhatsAppBusinessAccount',
    'PhoneNumber',
    'FlowchartTemplate',
    'TestPathwayChatLog',
    'WhatsAppTemplate',
    'Broadcast',
    'ContactList',
    'Contact',
    'AnalyticsData',
    'ShopifyIntegration',
    'MetaOAuthLink'
]