# Backend API Documentation - Blink AI

## Table of Contents
1. [Overview](#overview)
2. [External APIs](#external-apis)
3. [Internal API Endpoints](#internal-api-endpoints)
4. [Authentication & Security](#authentication--security)
5. [Error Handling](#error-handling)
6. [Rate Limiting](#rate-limiting)
7. [Webhook Integration](#webhook-integration)
8. [Environment Configuration](#environment-configuration)

---

## Overview

Blink AI backend integrates with multiple external APIs and provides internal endpoints for frontend communication. The architecture uses Flask with SQLAlchemy for database operations and integrates with Meta's WhatsApp Business API, Groq AI API, and other services.

### Technology Stack
- **Framework**: Flask (Python)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **HTTP Client**: Python `requests` library
- **Authentication**: Meta OAuth 2.0
- **AI Integration**: Groq API
- **Real-time Communication**: WhatsApp Business API webhooks

---

## External APIs

### 1. Meta WhatsApp Business API (Graph API v18.0)

The primary integration for WhatsApp business messaging functionality.

#### Base URL
```
https://graph.facebook.com/v18.0/
```

#### Authentication
- **Method**: Bearer Token
- **Header**: `Authorization: Bearer {META_ACCESS_TOKEN}`
- **Token Type**: Long-lived User Access Token

#### Key Endpoints Used

##### 1.1 Send Messages
```http
POST /v18.0/{phone_number_id}/messages
Content-Type: application/json
Authorization: Bearer {META_ACCESS_TOKEN}

{
  "messaging_product": "whatsapp",
  "to": "{recipient_phone_number}",
  "type": "text",
  "text": {
    "body": "{message_content}"
  }
}
```

**Implementation:**
```python
def send_whatsapp_message(to_phone_number, message_text):
    """Send a WhatsApp message using the Graph API"""
    phone_number_id = os.environ.get('PHONE_NUMBER_ID')
    access_token = META_ACCESS_TOKEN
    
    url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'messaging_product': 'whatsapp',
        'to': to_phone_number,
        'type': 'text',
        'text': {'body': message_text}
    }
    
    response = requests.post(url, headers=headers, json=payload)
    return response.status_code == 200
```

##### 1.2 Webhook Verification
```http
GET /webhook?hub.mode=subscribe&hub.challenge={challenge}&hub.verify_token={verify_token}
```

**Implementation:**
```python
@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    """Handle WhatsApp webhook verification and message notifications"""
    if request.method == 'GET':
        # Webhook verification
        challenge = request.args.get('hub.challenge')
        verify_token = request.args.get('hub.verify_token')
        
        if verify_token == VERIFY_TOKEN:
            return challenge
        return "Invalid verification token", 403
```

##### 1.3 Get Business Accounts
```http
GET /v18.0/me/businesses?access_token={access_token}
```

**Implementation:**
```python
def fetch_business_accounts(access_token):
    """Fetch Business Manager accounts"""
    url = "https://graph.facebook.com/v18.0/me/businesses"
    params = {'access_token': access_token}
    
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json().get('data', [])
    return []
```

##### 1.4 Get WABA Phone Numbers
```http
GET /v18.0/{waba_id}/phone_numbers?access_token={access_token}
```

**Implementation:**
```python
def get_waba_phone_numbers(access_token, waba_id):
    """Get all phone numbers registered in a WABA"""
    url = f"https://graph.facebook.com/v18.0/{waba_id}/phone_numbers"
    params = {'access_token': access_token}
    
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json().get('data', [])
    return []
```

##### 1.5 Token Validation
```http
GET /v18.0/debug_token?input_token={token}&access_token={token}
```

**Implementation:**
```python
def validate_access_token(access_token):
    """Validate access token and check expiration"""
    url = f"https://graph.facebook.com/v18.0/debug_token"
    params = {
        'input_token': access_token,
        'access_token': access_token
    }
    
    response = requests.get(url, params=params)
    if response.status_code == 200:
        token_data = response.json()
        return token_data.get('data', {})
    return None
```

#### Error Handling
- **401 Unauthorized**: Invalid or expired access token
- **400 Bad Request**: Invalid phone number or message format
- **403 Forbidden**: Insufficient permissions
- **429 Too Many Requests**: Rate limit exceeded

#### Rate Limits
- **Messaging**: 1000 messages per day (varies by tier)
- **API Calls**: 200 calls per hour per app

---

### 2. OpenRouter AI API

Advanced AI integration for natural language processing and conversation generation through OpenRouter's unified API.

#### Base URL
```
https://openrouter.ai/api/v1/
```

#### Authentication
- **Method**: Bearer Token
- **Header**: `Authorization: Bearer {OPENROUTER_API_KEY}`
- **Token Type**: API Key

#### Key Endpoints Used

##### 2.1 Chat Completions
```http
POST /chat/completions
Content-Type: application/json
Authorization: Bearer {OPENROUTER_API_KEY}

{
  "model": "openai/gpt-4o-mini",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful assistant."
    },
    {
      "role": "user", 
      "content": "Generate a conversation flow for a restaurant booking."
    }
  ],
  "max_tokens": 1000,
  "temperature": 0.7
}
```

**Implementation:**
```python
def generate_smart_reply(user_input, node_prompt=None, node_id=None, flowchart_id=None):
    """Generate AI response using OpenRouter API with node-based control"""
    openrouter_api_key = os.environ.get('OPENROUTER_API_KEY')
    
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {openrouter_api_key}",
        "Content-Type": "application/json"
    }
    
    # Strict system prompt for node-based control
    system_prompt = """
    You are a WhatsApp chatbot assistant. Follow these STRICT rules:
    1. ONLY respond to the current node's specific instructions
    2. DO NOT jump ahead to completion or confirmation responses
    3. Stay focused on the current step only
    4. Keep responses concise and relevant
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"CURRENT NODE: {node_prompt}\\n\\nUser: {user_input}"}
    ]
    
    data = {
        "model": "openai/gpt-4o-mini",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1000
    }
    
    response = requests.post(url, headers=headers, json=data, timeout=30)
    
    if response.status_code == 200:
        result = response.json()
        return result["choices"][0]["message"]["content"]
    return None
```

##### 2.2 Flowchart Generation
```python
def generate_ai_flowchart(prompt):
    """Generate structured flowchart using OpenRouter API"""
    system_prompt = """
    Generate a WhatsApp chatbot conversation flow in JSON format.
    Create structured nodes with proper connections and conversation logic.
    """
    
    data = {
        "model": "openai/gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 1500,
        "temperature": 0.7
    }
    
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=data
    )
    
    if response.status_code == 200:
        result = response.json()
        return parse_flowchart_json(result["choices"][0]["message"]["content"])
    return None
```

#### Models Available
- **llama-3.3-70b-versatile**: Primary model for conversation generation
- **llama-3-70b-8192**: Alternative model (deprecated)
- **mixtral-8x7b-32768**: Fallback model

#### Error Handling
- **401 Unauthorized**: Invalid API key
- **400 Bad Request**: Invalid request format
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Service unavailable

#### Rate Limits
- **Free Tier**: 100 requests per minute
- **Paid Tier**: 1000 requests per minute

---

### 3. Meta OAuth 2.0 API

Authentication and authorization for Meta platform access.

#### Base URL
```
https://www.facebook.com/v18.0/dialog/oauth
```

#### OAuth Flow Implementation

##### 3.1 Authorization URL Generation
```python
def generate_oauth_url():
    """Generate Meta OAuth authorization URL"""
    params = {
        'client_id': CLIENT_ID,
        'redirect_uri': REDIRECT_URI,
        'scope': 'business_management,whatsapp_business_management,whatsapp_business_messaging',
        'response_type': 'code'
    }
    
    return f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(params)}"
```

##### 3.2 Token Exchange
```python
def exchange_code_for_token(authorization_code):
    """Exchange authorization code for access token"""
    url = "https://graph.facebook.com/v18.0/oauth/access_token"
    
    data = {
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'code': authorization_code,
        'redirect_uri': REDIRECT_URI
    }
    
    response = requests.post(url, data=data)
    if response.status_code == 200:
        return response.json().get('access_token')
    return None
```

#### Required Scopes
- **business_management**: Access to business accounts
- **whatsapp_business_management**: WABA management
- **whatsapp_business_messaging**: Send/receive messages

---

## Internal API Endpoints

### 1. Authentication Endpoints

#### 1.1 Home Page
```http
GET /
```
**Description**: Main landing page with OAuth login option  
**Response**: HTML template with authentication status

#### 1.2 OAuth Authorization
```http
GET /authorize
```
**Description**: Redirects to Meta OAuth authorization  
**Response**: 302 redirect to Meta OAuth URL

#### 1.3 OAuth Callback
```http
GET /callback?code={authorization_code}
```
**Description**: Handles OAuth callback and token exchange  
**Parameters**: 
- `code`: Authorization code from Meta
**Response**: 302 redirect to dashboard or error page

#### 1.4 Logout
```http
POST /api/logout
```
**Description**: Clears session and logs out user  
**Response**: JSON success message

---

### 2. Flowchart Management Endpoints

#### 2.1 Flow Builder Page
```http
GET /flow-builder?id={flowchart_id}
```
**Description**: Visual flowchart editor interface  
**Parameters**:
- `id` (optional): Flowchart ID to load
**Response**: HTML template with flowchart data

#### 2.2 AI Generator Page
```http
GET /ai-generator
```
**Description**: AI flowchart generation form  
**Response**: HTML template with generation form

#### 2.3 Generate AI Flowchart
```http
POST /generate-ai-flowchart
```
**Description**: Generate flowchart from natural language prompt  
**Request Body**:
```json
{
  "business_type": "restaurant",
  "business_description": "Fine dining restaurant",
  "goals": "Take reservations and handle inquiries",
  "tone": "professional and friendly"
}
```
**Response**: 302 redirect to flow builder with generated flowchart

#### 2.4 API Generate Flowchart
```http
POST /api/generate-flowchart
```
**Description**: API endpoint for flowchart generation  
**Request Body**:
```json
{
  "prompt": "Create a booking system for a spa",
  "business_type": "wellness"
}
```
**Response**:
```json
{
  "success": true,
  "flowchart_id": "uuid-string",
  "nodes": [...],
  "edges": [...]
}
```

#### 2.5 Save Flowchart
```http
POST /save-flowchart
```
**Description**: Save flowchart to database  
**Request Body**:
```json
{
  "flowchart_id": "uuid-string",
  "name": "Restaurant Booking Flow",
  "description": "Handles table reservations",
  "flowchart_json": "{...}"
}
```
**Response**:
```json
{
  "success": true,
  "message": "Flowchart saved successfully"
}
```

---

### 3. WhatsApp Integration Endpoints

#### 3.1 Main Webhook
```http
POST /webhook
```
**Description**: Handles WhatsApp webhook notifications  
**Request Body**: Meta webhook payload
**Response**: 200 OK with message processing

#### 3.2 Enhanced Webhook
```http
POST /webhook/whatsapp
```
**Description**: Enhanced webhook with node-based control  
**Request Body**: Meta webhook payload
**Response**: 200 OK with AI-generated responses

#### 3.3 Chat History
```http
GET /chat-history
```
**Description**: View conversation history grouped by phone number  
**Response**: HTML template with chat history

#### 3.4 Chat Conversation
```http
GET /chat-conversation/{phone_number}
```
**Description**: View full conversation for specific phone number  
**Parameters**:
- `phone_number`: WhatsApp phone number
**Response**: HTML template with conversation details

---

### 4. Test Pathway Endpoints

#### 4.1 Test Pathway Page
```http
GET /test-pathway?id={flowchart_id}
```
**Description**: Test flowchart simulation interface  
**Parameters**:
- `id`: Flowchart ID to test
**Response**: HTML template with test interface

#### 4.2 Generate Test Response
```http
POST /api/test-pathway/generate-response
```
**Description**: Generate AI response for test pathway  
**Request Body**:
```json
{
  "flowchart_id": "uuid-string",
  "user_input": "I want to book a table",
  "conversation_history": [...],
  "current_node": "node_1"
}
```
**Response**:
```json
{
  "success": true,
  "response": "I'd be happy to help you book a table.",
  "next_node": "node_2",
  "response_type": "dynamic"
}
```

#### 4.3 Load Flowchart for Testing
```http
POST /api/test-pathway/load-flowchart
```
**Description**: Load flowchart data for testing  
**Request Body**:
```json
{
  "flowchart_id": "uuid-string"
}
```
**Response**:
```json
{
  "success": true,
  "flowchart": {
    "nodes": [...],
    "edges": [...],
    "globalConfig": {...}
  }
}
```

---

## Environment Configuration

### Required Environment Variables

#### Meta WhatsApp Business API
```bash
META_ACCESS_TOKEN=your_long_lived_access_token
WABA_ID=your_whatsapp_business_account_id
PHONE_NUMBER_ID=your_phone_number_id
VERIFY_TOKEN=your_webhook_verify_token
META_APP_ID=your_meta_app_id
META_APP_SECRET=your_meta_app_secret
```

#### OpenRouter AI API
```bash
OPENROUTER_API_KEY=your_openrouter_api_key
```

#### Database Configuration
```bash
DATABASE_URL=postgresql://username:password@host:port/database
```

#### Flask Configuration
```bash
SESSION_SECRET=your_session_secret_key
FLASK_ENV=development
```

---

## Authentication & Security

### Session Management
- **Session Storage**: Flask sessions with secure cookies
- **Session Timeout**: 24 hours default
- **Session Variables**: `access_token`, `user_id`, `waba_id`

### Token Security
- **Access Token**: Stored in session, validated on each request
- **API Keys**: Environment variables only
- **Token Validation**: Automatic expiration checking

### Input Validation
- **SQL Injection**: Prevented by SQLAlchemy ORM
- **XSS Protection**: Jinja2 template escaping
- **Phone Number Validation**: Format checking and sanitization

---

## Error Handling

### HTTP Status Codes
- **200 OK**: Successful request
- **201 Created**: Resource created successfully
- **400 Bad Request**: Invalid request format
- **401 Unauthorized**: Authentication required
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource not found
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server error

### Error Response Format
```json
{
  "success": false,
  "error": "Error message",
  "error_code": "ERROR_CODE",
  "details": {
    "field": "specific error details"
  }
}
```

---

## Rate Limiting

### External API Limits

#### Meta WhatsApp Business API
- **Messages**: 1000/day (varies by business verification)
- **API Calls**: 200/hour per app
- **Webhook**: No specific limit

#### Groq API
- **Free Tier**: 100 requests/minute
- **Paid Tier**: 1000 requests/minute
- **Token Limits**: 8192 tokens per request

---

## Best Practices

### API Integration
- **Error Handling**: Always handle API errors gracefully
- **Timeouts**: Set appropriate timeouts for external requests
- **Retries**: Implement retry logic for transient failures
- **Rate Limiting**: Respect API rate limits

### Security
- **Environment Variables**: Never hardcode API keys
- **Token Rotation**: Implement token refresh mechanisms
- **Input Validation**: Validate all user inputs
- **HTTPS**: Use HTTPS for all external communications

---

**Last Updated**: July 14, 2025  
**Version**: 1.0.0  
**Author**: Blink AI Development Team