-- Complete Database Schema Export
-- Generated for migration to new project

-- Table: abandoned_carts
CREATE TABLE abandoned_carts (
    id INTEGER NOT NULL DEFAULT nextval('abandoned_carts_id_seq'::regclass),
    phone_number VARCHAR(20) NOT NULL,
    cart_url VARCHAR(500) NOT NULL,
    cart_value FLOAT NOT NULL,
    items TEXT NOT NULL,
    reminder_sent BOOLEAN,
    recovered BOOLEAN,
    created_at TIMESTAMP,
    user_id UUID
);

-- Table: analytics_data
CREATE TABLE analytics_data (
    id INTEGER NOT NULL DEFAULT nextval('analytics_data_id_seq'::regclass),
    waba_id VARCHAR(100) NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value INTEGER NOT NULL,
    date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: broadcasts
CREATE TABLE broadcasts (
    id INTEGER NOT NULL DEFAULT nextval('broadcasts_id_seq'::regclass),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'draft'::character varying,
    templates json,
    user_id VARCHAR(36) NOT NULL,
    waba_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    scheduled_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- Table: business_accounts
CREATE TABLE business_accounts (
    id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    user_id INTEGER,
    created_at TIMESTAMP
);

-- Table: business_managers
CREATE TABLE business_managers (
    id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP,
    last_synced TIMESTAMP,
    user_id UUID
);

-- Table: cart_reminders
CREATE TABLE cart_reminders (
    id INTEGER NOT NULL DEFAULT nextval('cart_reminders_id_seq'::regclass),
    template_name VARCHAR(255) NOT NULL,
    promo_code VARCHAR(100),
    interval_minutes INTEGER NOT NULL,
    active BOOLEAN,
    created_at TIMESTAMP,
    user_id UUID
);

-- Table: chat_logs
CREATE TABLE chat_logs (
    id INTEGER NOT NULL DEFAULT nextval('chat_logs_id_seq'::regclass),
    from_number VARCHAR(20) NOT NULL,
    to_number VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    message_type VARCHAR(50),
    role VARCHAR(10) NOT NULL,
    timestamp TIMESTAMP,
    webhook_id VARCHAR(100),
    waba_id VARCHAR(100)
);

-- Table: contact_lists
CREATE TABLE contact_lists (
    id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    user_id UUID NOT NULL,
    created_at TIMESTAMP
);

-- Table: contacts
CREATE TABLE contacts (
    id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    list_id UUID NOT NULL,
    user_id UUID NOT NULL,
    created_at TIMESTAMP,
    attributes JSONB,
    sms_opt_in BOOLEAN DEFAULT false,
    sms_opt_in_at TIMESTAMP,
    sms_opt_in_source VARCHAR(255)
);

-- Table: data_sync_logs
CREATE TABLE data_sync_logs (
    id INTEGER NOT NULL DEFAULT nextval('data_sync_logs_id_seq'::regclass),
    sync_type VARCHAR(50) NOT NULL,
    sync_status VARCHAR(20) NOT NULL,
    records_synced INTEGER,
    error_message TEXT,
    sync_started_at TIMESTAMP,
    sync_completed_at TIMESTAMP,
    user_id VARCHAR(36)
);

-- Table: flowchart_templates
CREATE TABLE flowchart_templates (
    id VARCHAR(36) NOT NULL,
    user_email VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    flowchart_json TEXT NOT NULL,
    is_saved BOOLEAN,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    waba_id VARCHAR(100),
    display_phone_number VARCHAR(20),
    user_id UUID
);

-- Table: phone_numbers
CREATE TABLE phone_numbers (
    id VARCHAR(100) NOT NULL,
    display_phone_number VARCHAR(20),
    verified_name VARCHAR(255),
    status VARCHAR(50),
    verification_status VARCHAR(50),
    waba_id VARCHAR(100),
    created_at TIMESTAMP,
    last_synced TIMESTAMP,
    user_id VARCHAR(36)
);

-- Table: shopify_integrations
CREATE TABLE shopify_integrations (
    id INTEGER NOT NULL DEFAULT nextval('shopify_integrations_id_seq'::regclass),
    user_id UUID NOT NULL,
    hostname VARCHAR(255) NOT NULL,
    api_key VARCHAR(255) NOT NULL,
    secret_key TEXT NOT NULL,
    access_token TEXT NOT NULL,
    created_at TIMESTAMP
);

-- Table: test_pathway_chat_logs
CREATE TABLE test_pathway_chat_logs (
    id INTEGER NOT NULL DEFAULT nextval('test_pathway_chat_logs_id_seq'::regclass),
    flowchart_id VARCHAR(36),
    sender VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    phone_number VARCHAR(20),
    node_id VARCHAR(100),
    response_type VARCHAR(50),
    timestamp TIMESTAMP
);

-- Table: user_details
CREATE TABLE user_details (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'unverified'::character varying,
    phone_number VARCHAR(20),
    first_name VARCHAR(100),
    last_name VARCHAR(100)
);

-- Table: user_sessions
CREATE TABLE user_sessions (
    id INTEGER NOT NULL DEFAULT nextval('user_sessions_id_seq'::regclass),
    user_email VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20),
    flowchart_id VARCHAR(36),
    session_start TIMESTAMP,
    session_end TIMESTAMP,
    waba_id VARCHAR(100)
);

-- Table: users
CREATE TABLE users (
    id INTEGER NOT NULL DEFAULT nextval('users_id_seq'::regclass),
    email VARCHAR(255) NOT NULL,
    whatsapp_phone VARCHAR(20),
    meta_access_token TEXT,
    waba_id VARCHAR(100),
    phone_number_id VARCHAR(100),
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Table: whatsapp_business_accounts
CREATE TABLE whatsapp_business_accounts (
    waba_id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    business_manager_id VARCHAR(100),
    created_at TIMESTAMP,
    last_synced TIMESTAMP,
    phone_number VARCHAR(20),
    phone_number_id VARCHAR(100),
    access_token TEXT,
    business_name VARCHAR(255),
    user_id UUID NOT NULL,
    waba_internal_id INTEGER NOT NULL DEFAULT nextval('whatsapp_business_accounts_waba_internal_id_seq'::regclass)
);

-- Table: whatsapp_templates
CREATE TABLE whatsapp_templates (
    id INTEGER NOT NULL DEFAULT nextval('whatsapp_templates_id_seq'::regclass),
    template_id VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(50) DEFAULT 'MARKETING'::character varying,
    language VARCHAR(10) DEFAULT 'en'::character varying,
    status VARCHAR(50) DEFAULT 'PENDING'::character varying,
    waba_id VARCHAR(100) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    components JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- PRIMARY KEY CONSTRAINTS
ALTER TABLE abandoned_carts ADD CONSTRAINT abandoned_carts_pkey PRIMARY KEY (id);
ALTER TABLE analytics_data ADD CONSTRAINT analytics_data_pkey PRIMARY KEY (id);
ALTER TABLE broadcasts ADD CONSTRAINT broadcasts_pkey PRIMARY KEY (id);
ALTER TABLE business_accounts ADD CONSTRAINT business_accounts_pkey PRIMARY KEY (id);
ALTER TABLE business_managers ADD CONSTRAINT business_managers_pkey PRIMARY KEY (id);
ALTER TABLE cart_reminders ADD CONSTRAINT cart_reminders_pkey PRIMARY KEY (id);
ALTER TABLE chat_logs ADD CONSTRAINT chat_logs_pkey PRIMARY KEY (id);
ALTER TABLE contact_lists ADD CONSTRAINT contact_lists_pkey PRIMARY KEY (id);
ALTER TABLE contacts ADD CONSTRAINT contacts_pkey PRIMARY KEY (id);
ALTER TABLE data_sync_logs ADD CONSTRAINT data_sync_logs_pkey PRIMARY KEY (id);
ALTER TABLE flowchart_templates ADD CONSTRAINT flowchart_templates_pkey PRIMARY KEY (id);
ALTER TABLE phone_numbers ADD CONSTRAINT phone_numbers_pkey PRIMARY KEY (id);
ALTER TABLE shopify_integrations ADD CONSTRAINT shopify_integrations_pkey PRIMARY KEY (id);
ALTER TABLE test_pathway_chat_logs ADD CONSTRAINT test_pathway_chat_logs_pkey PRIMARY KEY (id);
ALTER TABLE user_details ADD CONSTRAINT user_details_pkey PRIMARY KEY (id);
ALTER TABLE user_sessions ADD CONSTRAINT user_sessions_pkey PRIMARY KEY (id);
ALTER TABLE users ADD CONSTRAINT users_pkey PRIMARY KEY (id);
ALTER TABLE whatsapp_business_accounts ADD CONSTRAINT whatsapp_business_accounts_pkey PRIMARY KEY (waba_id);
ALTER TABLE whatsapp_templates ADD CONSTRAINT whatsapp_templates_pkey PRIMARY KEY (id);

-- FOREIGN KEY CONSTRAINTS
ALTER TABLE abandoned_carts ADD CONSTRAINT abandoned_carts_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE business_accounts ADD CONSTRAINT business_accounts_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id);
ALTER TABLE business_managers ADD CONSTRAINT business_managers_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE business_managers ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE cart_reminders ADD CONSTRAINT cart_reminders_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE contact_lists ADD CONSTRAINT contact_lists_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE contacts ADD CONSTRAINT contacts_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE contacts ADD CONSTRAINT contacts_list_id_fkey FOREIGN KEY (list_id) REFERENCES contact_lists(id);
ALTER TABLE phone_numbers ADD CONSTRAINT phone_numbers_waba_id_fkey FOREIGN KEY (waba_id) REFERENCES whatsapp_business_accounts(waba_id);
ALTER TABLE shopify_integrations ADD CONSTRAINT shopify_integrations_user_id_fkey FOREIGN KEY (user_id) REFERENCES user_details(id);
ALTER TABLE test_pathway_chat_logs ADD CONSTRAINT test_pathway_chat_logs_flowchart_id_fkey FOREIGN KEY (flowchart_id) REFERENCES flowchart_templates(id);
ALTER TABLE user_sessions ADD CONSTRAINT user_sessions_flowchart_id_fkey FOREIGN KEY (flowchart_id) REFERENCES flowchart_templates(id);
ALTER TABLE whatsapp_business_accounts ADD CONSTRAINT whatsapp_business_accounts_business_manager_id_fkey FOREIGN KEY (business_manager_id) REFERENCES business_managers(id);

-- UNIQUE CONSTRAINTS
ALTER TABLE phone_numbers ADD CONSTRAINT unique_phone_user UNIQUE (display_phone_number);
ALTER TABLE phone_numbers ADD CONSTRAINT unique_phone_user UNIQUE (user_id);
ALTER TABLE user_details ADD CONSTRAINT user_details_email_key UNIQUE (email);
ALTER TABLE users ADD CONSTRAINT users_email_key UNIQUE (email);
ALTER TABLE whatsapp_templates ADD CONSTRAINT whatsapp_templates_template_id_waba_id_key UNIQUE (template_id);
ALTER TABLE whatsapp_templates ADD CONSTRAINT whatsapp_templates_template_id_waba_id_key UNIQUE (waba_id);

