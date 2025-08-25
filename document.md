# Blink AI - WhatsApp Automation Platform

## Project Overview

Blink AI is a comprehensive WhatsApp automation platform that enables businesses to create intelligent, conversational chatbots using visual flowchart builders. The platform integrates Meta's WhatsApp Business API with advanced AI capabilities to provide seamless customer engagement and automated workflows.

### Key Features

- **Visual Flowchart Builder**: Drag-and-drop interface for creating conversation flows
- **AI-Powered Chat Generation**: Auto-generate flowcharts using natural language prompts
- **Real-Time WhatsApp Integration**: Live webhook processing for immediate message responses
- **Node-Based Control System**: Strict sequential conversation flow management
- **Test Pathway Simulator**: Test flowcharts before deployment
- **Comprehensive Analytics**: Real-time chat metrics and conversation tracking
- **Database Persistence**: PostgreSQL storage for flowcharts and conversation history

## Technology Stack

### Backend
- **Framework**: Flask (Python)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **AI Engine**: OpenRouter API (openai/gpt-4o-mini model)
- **Authentication**: Meta OAuth 2.0
- **API Integration**: Meta WhatsApp Business API

### Frontend
- **Templates**: Jinja2 with server-side rendering
- **Styling**: Tailwind CSS
- **JavaScript**: Vanilla JS (no React framework)
- **UI Components**: Custom SVG-based flowchart visualization

### External Services
- **WhatsApp Business API**: Meta Graph API v18.0
- **AI Processing**: Groq API for natural language processing
- **Database Hosting**: PostgreSQL (Neon hosting service)

## System Architecture

### Core Components

#### 1. Flask Application (`app.py`)
The main application file containing:
- OAuth authentication flow
- WhatsApp webhook handlers
- AI integration endpoints
- Database operations
- Session management

#### 2. Database Models (`models.py`)
- **User**: WhatsApp Business account information
- **ChatLog**: Message history with role classification
- **FlowchartTemplate**: AI-generated flowchart storage
- **BusinessAccount**: Meta Business Manager accounts
- **TestPathwayChatLog**: Test conversation logs
- **UserSession**: Session tracking for test pathways

#### 3. Templates (`templates/`)
- **layout.html**: Base template with navigation
- **flow_builder.html**: Visual flowchart editor
- **ai_generator.html**: AI flowchart generation form
- **test_pathway.html**: Flowchart testing interface
- **dashboard.html**: Analytics and metrics dashboard
- **chat_history.html**: Conversation history viewer

#### 4. Static Assets (`static/`)
- **flow_builder.js**: Flowchart manipulation logic
- **test_pathway.js**: Test simulation functionality
- **CSS**: Custom styling and Tailwind configurations

## Key Features Deep Dive

### 1. Visual Flowchart Builder

The flowchart builder provides a modern, intuitive interface for creating conversation flows:

**Features:**
- Drag-and-drop node creation
- Visual edge connections between nodes
- Real-time node editing with right-side drawer
- Color-coded node types (greeting, question, response)
- SVG-based rendering for smooth interactions

**Node Types:**
- **Greeting Nodes**: Welcome messages and introductions
- **Question Nodes**: Information gathering steps
- **Response Nodes**: AI-generated replies based on user input
- **Alternative Nodes**: Fallback options and error handling

### 2. AI-Powered Flowchart Generation

The AI Generator creates complete conversation flows from simple prompts:

**Process:**
1. User enters business description and goals
2. Groq API generates structured flowchart JSON
3. System creates interconnected nodes and edges
4. Flowchart rendered in visual builder
5. User can edit and customize generated flow

**AI Prompt Structure:**
```
#Background: Business context and objectives
#Goal: Specific conversation outcomes
#Tone: Communication style preferences
```

### 3. Node-Based Control System

The platform implements strict sequential conversation flow:

**Key Features:**
- **Sequential Progression**: Each user message advances to next node
- **Context Preservation**: Conversation history maintained per user
- **Strict AI Prompting**: AI responses limited to current node instructions
- **Anti-Jumping Logic**: Prevents AI from skipping ahead in flowchart
- **Error Handling**: Fallback responses for off-topic queries

**Flow Control Logic:**
```python
def determine_current_node(conversation_history, flowchart_data):
    # Analyzes conversation to determine current position
    # Returns appropriate node based on user responses
```

### 4. WhatsApp Integration

Real-time message processing with Meta's WhatsApp Business API:

**Webhook Flow:**
1. Receive message from WhatsApp webhook
2. Load user's active flowchart from database
3. Determine current node based on conversation history
4. Generate AI response using node-specific prompt
5. Send response back to WhatsApp
6. Log interaction in database

**Message Processing:**
- Automatic user session creation/detection
- Phone number validation and formatting
- Message type handling (text, media, etc.)
- Delivery status tracking

### 5. Test Pathway Simulator

Comprehensive testing environment for flowchart validation:

**Features:**
- Simulated chat interface
- Real-time decision info panel
- Conversation history tracking
- Node progression visualization
- Error detection and debugging

**Testing Process:**
1. Load flowchart from database
2. Initialize test session
3. Process user inputs through node logic
4. Display AI responses and decision paths
5. Log test conversations for analysis

## Database Schema

### Core Tables

#### Users
```sql
CREATE TABLE user (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    meta_access_token VARCHAR(512),
    waba_id VARCHAR(64),
    phone_number_id VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### FlowchartTemplate
```sql
CREATE TABLE flowchart_template (
    id VARCHAR(36) PRIMARY KEY,  -- UUID
    user_email VARCHAR(120) NOT NULL,
    name VARCHAR(100),
    description TEXT,
    flowchart_json TEXT NOT NULL,
    is_saved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### TestPathwayChatLog
```sql
CREATE TABLE test_pathway_chat_log (
    id VARCHAR(36) PRIMARY KEY,  -- UUID
    flowchart_id VARCHAR(36) REFERENCES flowchart_template(id),
    sender VARCHAR(20) NOT NULL,  -- 'user' or 'assistant'
    message TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    node_id VARCHAR(50),
    response_type VARCHAR(20) DEFAULT 'dynamic'
);
```

## API Endpoints

### Authentication
- `GET /`: Home page with OAuth login
- `GET /authorize`: Redirect to Meta OAuth
- `GET /callback`: Handle OAuth callback
- `POST /api/logout`: Logout endpoint

### Flowchart Management
- `GET /flow-builder`: Visual flowchart editor
- `GET /ai-generator`: AI flowchart generation form
- `POST /generate-ai-flowchart`: Generate flowchart from prompt
- `POST /save-flowchart`: Save flowchart to database
- `GET /api/pathway-status/<pathway_id>`: Check pathway status

### WhatsApp Integration
- `POST /webhook`: WhatsApp webhook handler
- `POST /webhook/whatsapp`: Enhanced webhook with node-based control
- `GET /chat-history`: View conversation history
- `GET /chat-conversation/<phone_number>`: Specific conversation

### Test Pathway
- `GET /test-pathway`: Test simulation interface
- `POST /api/test-pathway/generate-response`: Generate AI responses
- `POST /api/test-pathway/load-flowchart`: Load flowchart data
- `POST /api/start-session`: Start test session
- `POST /api/end-session`: End test session
- `POST /api/log-message`: Log test messages

### Analytics
- `GET /dashboard`: Main analytics dashboard
- `GET /analytics`: Detailed analytics page
- `GET /api/chat-logs/<flowchart_id>`: Retrieve chat logs
- `GET /api/user-sessions/<flowchart_id>`: Get user sessions

## Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://username:password@host:port/database

# Meta WhatsApp Business API
META_ACCESS_TOKEN=your_meta_access_token
WABA_ID=your_whatsapp_business_account_id
PHONE_NUMBER_ID=your_phone_number_id

# AI Integration
OPENROUTER_API_KEY=your_openrouter_api_key

# Flask Configuration
SESSION_SECRET=your_session_secret
FLASK_ENV=development
```

### OAuth Configuration
```python
# Meta OAuth Settings
CLIENT_ID = "426361686419846"
REDIRECT_URI = "https://your-domain.repl.co/callback"
SCOPES = [
    "business_management",
    "whatsapp_business_management", 
    "whatsapp_business_messaging"
]
```

## Deployment

### Replit Deployment
The application is configured for Replit hosting:

1. **Dependencies**: Managed via `pyproject.toml`
2. **Startup Command**: `gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app`
3. **Port Configuration**: Application listens on port 5000
4. **Database**: PostgreSQL with connection pooling

### Production Considerations
- HTTPS required for WhatsApp webhook
- Rate limiting for API endpoints
- Token refresh mechanisms
- Error logging and monitoring
- Database backup and recovery

## Development Workflow

### Local Development
1. Install dependencies: `pip install -r requirements.txt`
2. Set environment variables
3. Initialize database: `python -c "from app import db; db.create_all()"`
4. Start development server: `python main.py`

### Testing
- **Unit Tests**: Individual component testing
- **Integration Tests**: WhatsApp API integration
- **UI Tests**: Flowchart builder functionality
- **Performance Tests**: Database query optimization

### Debugging
- Flask debug mode enabled
- Comprehensive logging throughout application
- Error handling with detailed stack traces
- Database query monitoring

## AI Integration Details

### OpenRouter AI API Integration
The platform uses OpenRouter's unified API with openai/gpt-4o-mini model for:
- Flowchart generation from natural language
- Context-aware conversation responses
- Node-specific AI prompting

### AI Response Generation
```python
def generate_smart_reply(user_input, node_prompt=None, node_id=None, flowchart_id=None):
    """Generate AI response with strict node-based control"""
    system_prompt = """
    You are a WhatsApp assistant following a structured conversation flow.
    - Stay within the current node instructions
    - Do not jump ahead in the conversation
    - Wait for user responses between steps
    - Provide focused, relevant responses only
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"CURRENT NODE INSTRUCTIONS: {node_prompt}\n\nUser message: {user_input}"}
    ]
    
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {openrouter_api_key}", "Content-Type": "application/json"},
        json={"model": "openai/gpt-4o-mini", "messages": messages, "max_tokens": 300, "temperature": 0.7}
    )
    
    return response.choices[0].message.content
```

## Security Considerations

### Authentication
- OAuth 2.0 with Meta platform
- Session-based authentication
- Token validation and refresh
- Secure token storage

### Data Protection
- SQL injection prevention with SQLAlchemy
- XSS protection in templates
- CORS configuration
- Input validation and sanitization

### API Security
- Webhook signature verification
- Rate limiting on endpoints
- Error handling without information disclosure
- Secure environment variable management

## Monitoring and Analytics

### Real-Time Metrics
- Message volume tracking
- Response time monitoring
- User engagement analytics
- Error rate tracking

### Dashboard Features
- Live chat statistics
- Conversation flow analysis
- User session tracking
- Performance metrics

### Logging System
- Comprehensive application logging
- Database operation tracking
- API request/response logging
- Error tracking and alerting

## Future Enhancements

### Planned Features
1. **Advanced Analytics**: Deeper conversation insights
2. **Multi-Language Support**: Internationalization
3. **Voice Messages**: Audio message processing
4. **Rich Media**: Image and document handling
5. **A/B Testing**: Flowchart optimization
6. **Custom Integrations**: Third-party service connections

### Technical Improvements
1. **Performance Optimization**: Database query optimization
2. **Scalability**: Load balancing and caching
3. **Mobile Optimization**: Responsive design improvements
4. **API Versioning**: Backward compatibility
5. **Automated Testing**: Comprehensive test coverage

## Troubleshooting

### Common Issues

#### WhatsApp Webhook Not Responding
1. Check Meta access token validity
2. Verify webhook URL configuration
3. Ensure HTTPS is enabled
4. Check database connectivity

#### AI Responses Not Working
1. Verify Groq API key
2. Check model availability
3. Review node prompt configuration
4. Validate conversation flow logic

#### Database Connection Issues
1. Check DATABASE_URL configuration
2. Verify PostgreSQL service status
3. Review connection pool settings
4. Check for SQL syntax errors

### Debug Tools
- Application logs in console
- Database query monitoring
- API response validation
- Test pathway simulation

## Support and Maintenance

### Regular Maintenance
- Database cleanup and optimization
- Log file rotation
- Token refresh monitoring
- Performance metric review

### Contact Information
- Technical Support: Available through platform
- Documentation Updates: Maintained in repository
- Bug Reports: GitHub issues or support channel

---

**Last Updated**: July 14, 2025  
**Version**: 1.0.0  
**Documentation Author**: Blink AI Development Team