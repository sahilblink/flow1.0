"""
WhatsApp Models
Database models for WhatsApp Business functionality
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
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
    user_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="business_accounts")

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
    waba_id = Column(String(100), ForeignKey('whatsapp_business_accounts.waba_id'), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<PhoneNumber {self.display_phone_number} (WABA: {self.waba_id})>'