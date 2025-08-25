
# Blink AI - WhatsApp Automation Platform Tech Stack

## Overview
Blink AI is a comprehensive WhatsApp automation platform that enables businesses to create intelligent, conversational chatbots using visual flowchart builders. The platform integrates Meta's WhatsApp Business API with advanced AI capabilities.

## Backend Technology Stack

### Core Framework
- **Flask** (Python 3.11+) - Web application framework
- **Gunicorn** - WSGI HTTP Server for production deployment
- **Werkzeug** - WSGI toolkit and debugging utilities

### Database Layer
- **PostgreSQL 16** - Primary relational database
- **SQLAlchemy 2.0.41+** - Object-Relational Mapping (ORM)
- **Flask-SQLAlchemy 3.1.1+** - Flask integration for SQLAlchemy
- **psycopg2-binary 2.9.10+** - PostgreSQL adapter for Python

### AI & Machine Learning
- **OpenAI SDK 1.93.0+** - OpenAI API client (used with OpenRouter)
- **OpenRouter API** - Unified AI API gateway
  - Primary Model: `openai/gpt-4o-mini`
  - Used for flowchart generation and conversation responses
- **Groq 0.29.0+** - Alternative AI provider
- **Anthropic 0.57.1+** - Claude AI integration
- **Google GenAI 1.25.0+** - Google AI services

### Authentication & APIs
- **Meta OAuth 2.0** - WhatsApp Business API authentication
- **Meta Graph API v18.0** - Facebook/WhatsApp Business integration
- **WhatsApp Business API** - Message sending and webhook processing

### HTTP & Networking
- **Requests 2.32.4+** - HTTP library for API calls
- **Flask-CORS 6.0.1+** - Cross-Origin Resource Sharing handling

### Data Validation & Utilities
- **Email-Validator 2.2.0+** - Email validation utilities
- **Python-dotenv 1.0.0+** - Environment variable management

## Frontend Technology Stack

### Core Technologies
- **HTML5** - Markup language
- **CSS3** - Styling with modern features
- **JavaScript (ES6+)** - Client-side scripting (Vanilla JS, no frameworks)
- **Jinja2** - Server-side templating engine

### CSS Framework & Styling
- **Tailwind CSS 4.1.11** - Utility-first CSS framework
- **PostCSS 8.5.6** - CSS post-processing
- **Autoprefixer 10.4.21** - CSS vendor prefixing
- **Font Awesome 6.0.0** - Icon library

### Build Tools & Development
- **Vite 6.3.5** - Frontend build tool and dev server
- **Node.js 20** - JavaScript runtime for build tools
- **npm** - Package manager

### React Components (Optional/Future)
- **React 19.1.0** - UI library (for future components)
- **React DOM 19.1.0** - React DOM rendering
- **React Router DOM 7.6.3** - Client-side routing
- **@vitejs/plugin-react 4.6.0** - Vite React plugin

## Database Schema

### Core Tables
- **users** - User account management
- **business_managers** - Meta Business Manager accounts
- **whatsapp_business_accounts** - WABA configurations
- **phone_numbers** - Registered WhatsApp phone numbers
- **flowchart_templates** - Visual flowchart storage
- **chat_logs** - Message history and conversations
- **test_pathway_chat_logs** - Flowchart testing logs
- **user_sessions** - User interaction sessions
- **analytics_data** - Performance metrics and analytics
- **data_sync_logs** - Business Manager sync history
- **business_accounts** - Business account information

## Development & Deployment

### Development Environment
- **Replit** - Cloud-based development platform
- **Nix Package Manager** - Reproducible development environment
- **Static Web Server** - Local development server
- **Flask Debug Mode** - Development debugging

### Production Deployment
- **Google Cloud Run** - Serverless container platform
- **Replit Deployments** - Integrated deployment solution
- **Environment Variables** - Configuration management

### Process Management
- **Gunicorn Workers** - Multi-process WSGI server
- **Replit Workflows** - Automated task execution
- **Health Checks** - Application monitoring

## External Integrations

### Meta/Facebook APIs
- **WhatsApp Business API** - Core messaging functionality
- **Meta Graph API** - Business account management
- **Meta OAuth** - Authentication and authorization
- **Webhook Processing** - Real-time message handling

### AI Services
- **OpenRouter** - AI model aggregation service
- **Multiple AI Providers** - Groq, Anthropic, OpenAI, Google

## File Storage & Data Management

### Configuration Files
- **.env** - Environment variables
- **pyproject.toml** - Python project configuration
- **requirements.txt** - Python dependencies
- **package.json** - Node.js dependencies
- **tailwind.config.js** - Tailwind CSS configuration

### Static Assets
- **JSON Files** - Chat logs and backup data
- **CSS/JS** - Custom styling and functionality
- **Templates** - Jinja2 HTML templates

## Security & Authentication

### Authentication Methods
- **Meta OAuth 2.0** - Primary authentication
- **Session Management** - Flask sessions
- **Token Validation** - Access token verification
- **CSRF Protection** - Cross-site request forgery prevention

### Data Security
- **Environment Variables** - Sensitive data protection
- **Database Encryption** - PostgreSQL built-in security
- **HTTPS** - Encrypted communications
- **Input Validation** - SQL injection prevention

## Monitoring & Analytics

### Application Monitoring
- **Flask Logging** - Comprehensive application logs
- **Database Query Monitoring** - Performance tracking
- **Error Handling** - Exception tracking and reporting

### Business Analytics
- **Custom Analytics Engine** - Performance metrics
- **Real-time Dashboards** - Business intelligence
- **Conversation Tracking** - User interaction analysis
- **Response Time Monitoring** - System performance

## Architecture Patterns

### Design Patterns
- **MVC Architecture** - Model-View-Controller separation
- **RESTful APIs** - Standard HTTP API design
- **Webhook Pattern** - Real-time event processing
- **Database Abstraction** - ORM-based data access

### Code Organization
- **Modular Structure** - Separated concerns
- **Template Inheritance** - Reusable UI components
- **Configuration Management** - Environment-based settings
- **Error Boundaries** - Graceful error handling

## Performance Optimizations

### Database Optimizations
- **Connection Pooling** - Efficient database connections
- **Query Optimization** - Indexed queries
- **Data Pagination** - Large dataset handling

### Frontend Optimizations
- **CSS Minification** - Reduced bundle size
- **JavaScript Optimization** - Efficient client-side code
- **Image Optimization** - Compressed assets

### Caching Strategies
- **Session Caching** - User state management
- **Template Caching** - Rendered page optimization
- **API Response Caching** - Reduced external API calls

## Development Tools

### Code Quality
- **Python Linting** - Code style enforcement
- **Error Tracking** - Exception monitoring
- **Debug Tools** - Development utilities

### Testing Framework
- **Unit Testing** - Component-level testing
- **Integration Testing** - API endpoint testing
- **Manual Testing** - UI/UX validation

## Version Control & Collaboration

### Repository Management
- **Git** - Version control system
- **Replit Git Integration** - Cloud-based repository
- **Branch Management** - Feature development workflow

## Future Technology Considerations

### Scalability Improvements
- **Redis** - Session storage and caching
- **Message Queues** - Asynchronous processing
- **Microservices** - Service decomposition
- **Load Balancing** - Traffic distribution

### Enhanced AI Features
- **Vector Databases** - Semantic search
- **Custom AI Models** - Domain-specific training
- **Multi-modal AI** - Image and voice processing

---

**Last Updated**: July 28, 2025  
**Version**: 1.0.0  
**Platform**: Replit Cloud Development Environment
