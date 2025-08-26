"""
Flowcharts Models
Database models for flowchart templates and testing
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.extensions import db

class FlowchartTemplate(db.Model):
    """Flowchart template storage"""
    __tablename__ = 'flowchart_templates'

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

    # Note: Relationship to UserDetails will be established via backref from models.py

class TestPathwayChatLog(db.Model):
    """Test pathway conversation logs"""
    __tablename__ = 'test_pathway_chat_logs'

    id = Column(Integer, primary_key=True)
    flowchart_id = Column(String(36), ForeignKey('flowchart_templates.id'))
    sender = Column(String(20), nullable=False)  # 'user' or 'assistant'
    message = Column(Text, nullable=False)
    phone_number = Column(String(20))
    node_id = Column(String(100))
    response_type = Column(String(50), default='dynamic')
    timestamp = Column(DateTime, default=datetime.utcnow)

    flowchart = relationship("FlowchartTemplate", backref="chat_logs")