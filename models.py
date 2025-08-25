from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, relationship, foreign
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class User(db.Model):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    whatsapp_phone = Column(String(20))
    meta_access_token = Column(Text)
    waba_id = Column(String(100))
    phone_number_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ChatLog(db.Model):
    __tablename__ = 'chat_logs'

    id = Column(Integer, primary_key=True)
    from_number = Column(String(20), nullable=False)
    to_number = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    message_type = Column(String(50), default='text')
    role = Column(String(10), nullable=False)  # 'user' or 'bot'
    waba_id = Column(String(100), nullable=True)  # Link to WhatsApp Business Account
    timestamp = Column(DateTime, default=datetime.utcnow)
    webhook_id = Column(String(100))

class FlowchartTemplate(db.Model):
    __tablename__ = 'flowchart_templates'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_email = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    flowchart_json = Column(Text, nullable=False)
    waba_id = Column(String(100), nullable=True)  # Associate with WhatsApp Business Account
    display_phone_number = Column(String(20), nullable=True)  # Display phone number for visibility
    is_saved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("UserDetails", backref="flowchart_templates")

class BusinessAccount(db.Model):
    __tablename__ = 'business_accounts'

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="business_accounts")

class TestPathwayChatLog(db.Model):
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

class UserSession(db.Model):
    __tablename__ = 'user_sessions'

    id = Column(Integer, primary_key=True)
    user_email = Column(String(255), nullable=False)
    phone_number = Column(String(20))
    flowchart_id = Column(String(36), ForeignKey('flowchart_templates.id'))
    waba_id = Column(String(100), nullable=True)  # Associate with WhatsApp Business Account
    session_start = Column(DateTime, default=datetime.utcnow)
    session_end = Column(DateTime)

    flowchart = relationship("FlowchartTemplate", backref="user_sessions")

# Business Manager models
class BusinessManagerAccount(db.Model):
    __tablename__ = 'business_managers'

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)  # UUID string
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserDetails", backref="business_managers")

class WhatsAppBusinessAccount(db.Model):
    __tablename__ = 'whatsapp_business_accounts'
    __table_args__ = (
        db.UniqueConstraint('waba_id', 'user_id', name='unique_waba_user'),
    )

    waba_internal_id = Column(Integer, primary_key=True, autoincrement=True)
    waba_id = Column(String(100), nullable=False, unique=True)  # Make waba_id unique for foreign key references
    name = Column(String(255), nullable=False)
    business_manager_id = Column(String(100), ForeignKey('business_managers.id'))
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=False)  # UUID string
    phone_number = Column(String(20), nullable=True)
    phone_number_id = Column(String(100), nullable=True)
    access_token = Column(Text, nullable=True)
    business_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)

    # Relationships
    business_manager = relationship("BusinessManagerAccount", backref="wabas")
    user = relationship("UserDetails", backref="waba_accounts")
    phone_numbers = relationship("PhoneNumber", backref="whatsapp_business_account", 
                                foreign_keys="PhoneNumber.waba_id", 
                                primaryjoin="WhatsAppBusinessAccount.waba_id == foreign(PhoneNumber.waba_id)")

class PhoneNumber(db.Model):
    __tablename__ = 'phone_numbers'

    id = Column(String(100), primary_key=True)
    phone_number_id = Column(String(100), nullable=True)  # Meta API phone number ID
    display_phone_number = Column(String(20))
    verified_name = Column(String(255))
    status = Column(String(50))
    verification_status = Column(String(50))
    waba_id = Column(String(100), ForeignKey('whatsapp_business_accounts.waba_id'), nullable=False)
    user_id = Column(String(36), ForeignKey('user_details.id'), nullable=True)  # Link to user
    created_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("UserDetails", backref="phone_numbers")
    
    def __repr__(self):
        return f'<PhoneNumber {self.display_phone_number} (WABA: {self.waba_id})>'

class DataSyncLog(db.Model):
    __tablename__ = 'data_sync_logs'

    id = Column(Integer, primary_key=True)
    user_id = Column(String(36), nullable=False)  # UUID string to match user_details.id
    sync_type = Column(String(50), nullable=False)
    sync_status = Column(String(20), nullable=False)  # 'success', 'failed', 'in_progress'
    records_synced = Column(Integer, default=0)
    error_message = Column(Text)
    sync_started_at = Column(DateTime, default=datetime.utcnow)
    sync_completed_at = Column(DateTime)

class AnalyticsData(db.Model):
    __tablename__ = 'analytics_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    waba_id = Column(String(100), nullable=False)  # Links to WhatsApp Business Account
    metric_name = Column(String(100), nullable=False)  # e.g., 'messages_sent', 'avg_response_time'
    metric_value = Column(Integer, nullable=False)  # The numeric value for the metric
    date = Column(db.Date, nullable=False, default=datetime.utcnow().date)  # Date the metric was recorded
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<AnalyticsData {self.metric_name}: {self.metric_value} on {self.date}>'

class UserDetails(db.Model):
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
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def create_user(email, password):
        """Create a new user with hashed password"""
        from werkzeug.security import generate_password_hash
        password_hash = generate_password_hash(password)
        return UserDetails(email=email, password_hash=password_hash)

class ShopifyIntegration(db.Model):
    __tablename__ = 'shopify_integrations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(UUID(as_uuid=True), db.ForeignKey('user_details.id'), nullable=False)
    hostname = db.Column(db.String(255), nullable=False)
    api_key = db.Column(db.String(255), nullable=False)
    secret_key = db.Column(db.Text, nullable=False)
    access_token = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("UserDetails", backref="shopify_integrations")

    def __repr__(self):
        return f'<ShopifyIntegration {self.hostname} for user {self.user_id}>'

class AbandonedCart(db.Model):
    __tablename__ = 'abandoned_carts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone_number = Column(String(20), nullable=False)
    cart_url = Column(String(500), nullable=False)
    cart_value = Column(db.Float, nullable=False)
    items = Column(Text, nullable=False)  # JSON stored as text
    reminder_sent = Column(Boolean, default=False)
    recovered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Optional: Link to user for better tracking - using UUID type to match user_details.id
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=True)
    user = relationship("UserDetails", backref="abandoned_carts")

    def __repr__(self):
        return f'<AbandonedCart {self.id}: {self.phone_number} - ${self.cart_value}>'

class CartReminder(db.Model):
    __tablename__ = 'cart_reminders'

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_name = Column(String(255), nullable=False)
    promo_code = Column(String(100), nullable=True)
    interval_minutes = Column(Integer, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Optional: Link to user for multi-tenant support - using UUID type to match user_details.id
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=True)
    user = relationship("UserDetails", backref="cart_reminders")

    def __repr__(self):
        return f'<CartReminder {self.id}: {self.template_name} - {self.interval_minutes}min>'

class WhatsAppTemplate(db.Model):
    __tablename__ = 'whatsapp_templates'

    id = Column(Integer, primary_key=True, autoincrement=True)  # Auto-incrementing integer ID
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
    __tablename__ = 'contact_lists'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to UserDetails
    user = relationship("UserDetails", backref="contact_lists")

    def __repr__(self):
        return f'<ContactList {self.name}>'

class Contact(db.Model):
    __tablename__ = 'contacts'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    phone_number = Column(String(30), nullable=False)  # Increased length for country codes
    list_id = Column(UUID(as_uuid=True), ForeignKey('contact_lists.id'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user_details.id'), nullable=False)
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