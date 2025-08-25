"""
Flask Extensions Initialization
Centralized extension management for better organization
"""
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from sqlalchemy.orm import DeclarativeBase

# Create base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize extensions
db = SQLAlchemy(model_class=Base)
cors = CORS()

# AI Client (will be initialized in services)
openai_client = None