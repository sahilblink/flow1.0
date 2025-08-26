"""
WhatsApp Models
Database models for WhatsApp Business functionality
"""
from datetime import datetime
import uuid
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.extensions import db

class ChatLog(db.Model):
    """Chat message logs"""
    __tablename__ = 'chat_logs'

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

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Note: Relationship to UserDetails will be established via backref from models.py

class UserSession(db.Model):
    """User session tracking for WhatsApp conversations"""
    __tablename__ = 'user_sessions'

    id = Column(Integer, primary_key=True)
    user_email = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    flowchart_id = Column(String(36), ForeignKey('flowchart_templates.id'))
    waba_id = Column(String(100), nullable=True)
    session_start = Column(DateTime, default=datetime.utcnow)
    session_end = Column(DateTime)

class BusinessManagerAccount(db.Model):
    """Business Manager accounts"""
    __tablename__ = 'business_managers'

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

class WhatsAppBusinessAccount(db.Model):
    """WhatsApp Business accounts"""
    __tablename__ = 'whatsapp_business_accounts'
    __table_args__ = (
        db.UniqueConstraint('waba_id', 'user_id', name='unique_waba_user'),
    )

    waba_internal_id = Column(Integer, primary_key=True, autoincrement=True)
    waba_id = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    business_manager_id = Column(String(100), ForeignKey('business_managers.id'))
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    phone_number = Column(String(20), nullable=True)
    phone_number_id = Column(String(100), nullable=True)
    access_token = Column(Text, nullable=True)
    business_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

class PhoneNumber(db.Model):
    """Phone numbers associated with WhatsApp Business accounts"""
    __tablename__ = 'phone_numbers'

    id = Column(String(100), primary_key=True)
    phone_number_id = Column(String(100), nullable=True)
    display_phone_number = Column(String(20))
    verified_name = Column(String(255))
    status = Column(String(50))
    verification_status = Column(String(50))
    waba_internal_id = Column(Integer, ForeignKey('whatsapp_business_accounts.waba_internal_id'), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<PhoneNumber {self.display_phone_number} (WABA Internal ID: {self.waba_internal_id})>'

class WhatsAppTemplate(db.Model):
    """WhatsApp message templates"""
    __tablename__ = 'whatsapp_templates'

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(String(100), nullable=False)  # Template ID from Meta API
    name = Column(String(255), nullable=False)
    category = Column(String(50), default='MARKETING')
    language = Column(String(10), default='en')
    status = Column(String(50), default='PENDING')
    components = Column(db.JSON)  # JSONB field for template components
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    waba_id = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship to UserDetails
    user = relationship("UserDetails", backref="whatsapp_templates")

    def __repr__(self):
        return f'<WhatsAppTemplate {self.name}: {self.status}>'

class Broadcast(db.Model):
    """Broadcast campaigns"""
    __tablename__ = 'broadcasts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(50), default='draft')  # draft, active, completed, paused
    templates = Column(db.JSON)  # Store array of template objects with delays
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    waba_id = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    scheduled_at = Column(DateTime)  # When to start the broadcast
    completed_at = Column(DateTime)  # When the broadcast was completed

    # Relationship to UserDetails
    user = relationship("UserDetails", backref="broadcasts")

    def __repr__(self):
        return f'<Broadcast {self.name}: {self.status}>'

    @property
    def flows(self):
        """Return number of templates/flows in this broadcast"""
        if self.templates and isinstance(self.templates, list):
            return len(self.templates)
        return 0

    @property
    def formatted_created_at(self):
        """Return formatted creation date"""
        if self.created_at:
            return self.created_at.strftime('%Y-%m-%d %H:%M')
        return 'Unknown'

class ContactList(db.Model):
    """Contact lists for organizing contacts"""
    __tablename__ = 'contact_lists'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to UserDetails
    user = relationship("UserDetails", backref="contact_lists")

    def __repr__(self):
        return f'<ContactList {self.name}>'

class Contact(db.Model):
    """Individual contacts"""
    __tablename__ = 'contacts'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    phone_number = Column(String(30), nullable=False)  # Increased length for country codes
    list_id = Column(String(36), ForeignKey('contact_lists.id'), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    attributes = Column(db.JSON, nullable=True)  # JSON field for additional contact data
    sms_opt_in = Column(Boolean, default=False, nullable=False)
    sms_opt_in_at = Column(DateTime, nullable=True)
    sms_opt_in_source = Column(String(255), nullable=True)

    # Relationships
    contact_list = relationship("ContactList", backref="contacts")
    user = relationship("UserDetails", backref="contacts")

    def __repr__(self):
        return f'<Contact {self.name}: {self.phone_number}>'