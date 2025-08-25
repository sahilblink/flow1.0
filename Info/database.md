
# Database Schema Documentation

This document provides complete information about your database schema for recreation in a new Replit app.

## Database Overview

Your application uses PostgreSQL with SQLAlchemy ORM and contains 19 main tables supporting a WhatsApp Business API management system with features like:
- Multi-user authentication and management
- WhatsApp Business Account integration
- Chat logging and analytics
- Flowchart/pathway management
- Broadcasting and templates
- Shopify integration for abandoned cart recovery
- Contact management

## Environment Variables Required

```bash
DATABASE_URL=your_postgresql_connection_string
META_APP_ID=your_meta_app_id
META_APP_SECRET=your_meta_app_secret
WABA_ID=your_waba_id
PHONE_NUMBER_ID=your_phone_number_id
VERIFY_TOKEN=your_verify_token
META_VERIFY_TOKEN=your_verify_token
SESSION_SECRET=your_session_secret
OPENROUTER_API_KEY=your_openrouter_api_key
SHOPIFY_WEBHOOK_SECRET=your_shopify_webhook_secret
SHOPIFY_API_KEY=your_shopify_api_key
SHOPIFY_API_SECRET=your_shopify_api_secret
SHOPIFY_SHOP_DOMAIN=your-shop.myshopify.com
FLASK_API_BASE_URL=http://0.0.0.0:5000
```

## Complete Table Schema

### 1. user_details (Primary User Management)
```sql
CREATE TABLE user_details (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone_number VARCHAR(20),
    status VARCHAR(20) NOT NULL DEFAULT 'unverified',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 2. users (Legacy User Table)
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    whatsapp_phone VARCHAR(20),
    meta_access_token TEXT,
    waba_id VARCHAR(100),
    phone_number_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3. business_managers
```sql
CREATE TABLE business_managers (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    user_id UUID REFERENCES user_details(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_synced TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4. whatsapp_business_accounts
```sql
CREATE TABLE whatsapp_business_accounts (
    waba_internal_id INTEGER PRIMARY KEY,
    waba_id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    business_manager_id VARCHAR(100) REFERENCES business_managers(id),
    user_id UUID NOT NULL REFERENCES user_details(id),
    phone_number VARCHAR(20),
    phone_number_id VARCHAR(100),
    access_token TEXT,
    business_name VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_synced TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_waba_user UNIQUE (waba_id, user_id)
);
```

### 5. phone_numbers
```sql
CREATE TABLE phone_numbers (
    id VARCHAR(100) PRIMARY KEY,
    phone_number_id VARCHAR(100),
    display_phone_number VARCHAR(20) UNIQUE,
    verified_name VARCHAR(255),
    status VARCHAR(50),
    verification_status VARCHAR(50),
    waba_id VARCHAR(100) NOT NULL REFERENCES whatsapp_business_accounts(waba_id),
    user_id VARCHAR(36) REFERENCES user_details(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_synced TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 6. chat_logs
```sql
CREATE TABLE chat_logs (
    id INTEGER PRIMARY KEY,
    from_number VARCHAR(20) NOT NULL,
    to_number VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    message_type VARCHAR(50) DEFAULT 'text',
    role VARCHAR(10) NOT NULL, -- 'user' or 'bot'
    waba_id VARCHAR(100),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    webhook_id VARCHAR(100)
);
```

### 7. flowchart_templates
```sql
CREATE TABLE flowchart_templates (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid(),
    user_email VARCHAR(255) NOT NULL,
    user_id UUID REFERENCES user_details(id),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    flowchart_json TEXT NOT NULL,
    waba_id VARCHAR(100),
    display_phone_number VARCHAR(20),
    is_saved BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 8. test_pathway_chat_logs
```sql
CREATE TABLE test_pathway_chat_logs (
    id INTEGER PRIMARY KEY,
    flowchart_id VARCHAR(36) REFERENCES flowchart_templates(id),
    sender VARCHAR(20) NOT NULL, -- 'user' or 'assistant'
    message TEXT NOT NULL,
    phone_number VARCHAR(20),
    node_id VARCHAR(100),
    response_type VARCHAR(50) DEFAULT 'dynamic',
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 9. user_sessions
```sql
CREATE TABLE user_sessions (
    id INTEGER PRIMARY KEY,
    user_email VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20),
    flowchart_id VARCHAR(36) REFERENCES flowchart_templates(id),
    waba_id VARCHAR(100),
    session_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    session_end TIMESTAMP
);
```

### 10. whatsapp_templates
```sql
CREATE TABLE whatsapp_templates (
    id INTEGER PRIMARY KEY,
    template_id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(50) DEFAULT 'MARKETING',
    language VARCHAR(10) DEFAULT 'en',
    status VARCHAR(50) DEFAULT 'PENDING',
    components JSONB,
    user_id VARCHAR(36) NOT NULL REFERENCES user_details(id),
    waba_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT whatsapp_templates_template_id_waba_id_key UNIQUE (template_id, waba_id)
);
```

### 11. broadcasts
```sql
CREATE TABLE broadcasts (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'draft', -- 'draft', 'active', 'completed', 'paused'
    templates JSON, -- Array of template objects with delays
    user_id VARCHAR(36) NOT NULL REFERENCES user_details(id),
    waba_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    scheduled_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

### 12. contact_lists
```sql
CREATE TABLE contact_lists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    user_id UUID NOT NULL REFERENCES user_details(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 13. contacts
```sql
CREATE TABLE contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    phone_number VARCHAR(30) NOT NULL, -- Increased for country codes
    list_id UUID NOT NULL REFERENCES contact_lists(id),
    user_id UUID NOT NULL REFERENCES user_details(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    attributes JSONB, -- Additional contact data
    sms_opt_in BOOLEAN DEFAULT false NOT NULL,
    sms_opt_in_at TIMESTAMP,
    sms_opt_in_source VARCHAR(255)
);
```

### 14. analytics_data
```sql
CREATE TABLE analytics_data (
    id INTEGER PRIMARY KEY,
    waba_id VARCHAR(100) NOT NULL,
    metric_name VARCHAR(100) NOT NULL, -- 'messages_sent', 'avg_response_time'
    metric_value INTEGER NOT NULL,
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 15. data_sync_logs
```sql
CREATE TABLE data_sync_logs (
    id INTEGER PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL, -- UUID string
    sync_type VARCHAR(50) NOT NULL,
    sync_status VARCHAR(20) NOT NULL, -- 'success', 'failed', 'in_progress'
    records_synced INTEGER DEFAULT 0,
    error_message TEXT,
    sync_started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sync_completed_at TIMESTAMP
);
```

### 16. shopify_integrations
```sql
CREATE TABLE shopify_integrations (
    id INTEGER PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES user_details(id),
    hostname VARCHAR(255) NOT NULL,
    api_key VARCHAR(255) NOT NULL,
    secret_key TEXT NOT NULL,
    access_token TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 17. abandoned_carts
```sql
CREATE TABLE abandoned_carts (
    id INTEGER PRIMARY KEY,
    phone_number VARCHAR(20) NOT NULL,
    cart_url VARCHAR(500) NOT NULL,
    cart_value FLOAT NOT NULL,
    items TEXT NOT NULL, -- JSON stored as text
    reminder_sent BOOLEAN DEFAULT false,
    recovered BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_id UUID REFERENCES user_details(id)
);
```

### 18. cart_reminders
```sql
CREATE TABLE cart_reminders (
    id INTEGER PRIMARY KEY,
    template_name VARCHAR(255) NOT NULL,
    promo_code VARCHAR(100),
    interval_minutes INTEGER NOT NULL,
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_id UUID REFERENCES user_details(id)
);
```

### 19. business_accounts (Legacy)
```sql
CREATE TABLE business_accounts (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Key Relationships

1. **user_details** is the main user table (UUID primary key)
2. **users** is legacy (Integer primary key) - some tables still reference it
3. **business_managers** → **user_details** (One user can have multiple business managers)
4. **whatsapp_business_accounts** → **business_managers** and **user_details**
5. **phone_numbers** → **whatsapp_business_accounts** (via waba_id)
6. **flowchart_templates** → **user_details**
7. **chat_logs** are linked via waba_id (no foreign key constraint)
8. **contacts** → **contact_lists** → **user_details**
9. **broadcasts** and **whatsapp_templates** → **user_details**
10. **shopify_integrations** → **user_details**

## Important Indexes Needed

```sql
-- Performance indexes
CREATE INDEX idx_chat_logs_waba_id ON chat_logs(waba_id);
CREATE INDEX idx_chat_logs_timestamp ON chat_logs(timestamp);
CREATE INDEX idx_phone_numbers_waba_id ON phone_numbers(waba_id);
CREATE INDEX idx_analytics_data_waba_date ON analytics_data(waba_id, date);
CREATE INDEX idx_flowchart_templates_user_id ON flowchart_templates(user_id);
CREATE INDEX idx_contacts_user_id ON contacts(user_id);
CREATE INDEX idx_contacts_list_id ON contacts(list_id);
```

## Data Migration Considerations

1. **UUID vs Integer IDs**: The system uses both UUID (user_details) and Integer (users) for user identification
2. **WABA ID Linking**: Many tables link via waba_id string rather than foreign keys
3. **JSON Fields**: Several tables use JSON/JSONB for flexible data storage
4. **Phone Number Normalization**: Consider standardizing phone number formats
5. **Timezone Handling**: All timestamps should be UTC

## Required Python Packages

```
Flask==2.3.3
Flask-SQLAlchemy==3.0.5
SQLAlchemy==2.0.21
psycopg2-binary==2.9.7
python-dotenv==1.0.0
requests==2.31.0
Werkzeug==2.3.7
```

## Database Creation Script

Use the exported `database_migration.sql` file which contains all table definitions, constraints, and relationships. This file includes:
- All CREATE TABLE statements
- Primary key constraints
- Foreign key constraints  
- Unique constraints
- Proper data types and defaults

## Notes for New Implementation

1. Start with `user_details` table as the foundation
2. Create business manager and WABA tables next
3. Set up proper foreign key relationships
4. Consider migrating away from the legacy `users` table
5. Implement proper indexing for performance
6. Use UUID consistently for new user references
7. Set up proper database connection pooling
8. Consider implementing database migrations for schema changes

This schema supports a full-featured WhatsApp Business API management platform with multi-user support, analytics, broadcasting, and e-commerce integration.
