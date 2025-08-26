"""
Authentication Models
User and authentication-related database models
"""
from datetime import datetime
import uuid
from sqlalchemy import Column, Integer, String, Text, DateTime
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db

class UserDetails(db.Model):
    """Enhanced user model with authentication"""
    __tablename__ = 'user_details'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(Text, unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    phone_number = Column(String(20), nullable=True)
    status = Column(String(20), nullable=False, default='unverified')
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<UserDetails {self.email}>'

    def check_password(self, password):
        """Check if provided password matches the stored hash"""
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def create_user(email, password):
        """Create a new user with hashed password"""
        password_hash = generate_password_hash(password)
        return UserDetails(email=email, password_hash=password_hash)