# WhatsApp Business OAuth Integration

## Overview
This project is a Flask-based web application designed to integrate with Meta's WhatsApp Business API via OAuth. Its primary purpose is to enable businesses to connect their WhatsApp Business accounts for automated messaging and customer management. The application aims to provide a streamlined interface for OAuth authentication, paving the way for advanced communication features and enhanced customer engagement.

## User Preferences
Preferred communication style: Simple, everyday language.

## Recent Changes (August 26, 2025)
- **Phone Number Sync Issue Resolved**: Fixed UserDetails model by removing non-existent 'name' field and adding proper first_name, last_name, phone_number fields
- **Enhanced Debugging**: Added comprehensive logging to phone sync function with detailed error handling around database commits
- **Database Schema Verification**: Confirmed all foreign key relationships work correctly between WhatsApp Business Accounts and phone numbers
- **Sync Testing**: Successfully verified 3 out of 4 WABAs sync phone numbers properly (1 WABA has no phone numbers configured in Meta)
- **Data Integrity**: Phone numbers table now contains 3 properly synced records with correct WABA associations

## System Architecture
The application employs a server-side rendered architecture using Flask for the backend and Jinja2 templates with Tailwind CSS for the frontend. Data persistence is managed via PostgreSQL with SQLAlchemy ORM. The core authentication mechanism utilizes the OAuth 2.0 flow with Meta's platform, including session management. The application features a base layout template with flash message support for user feedback. Key architectural decisions include:

-   **Frontend**: Jinja2 templates with Tailwind CSS for styling and responsive design.
-   **Backend**: Flask application responsible for routing, server-side template rendering, and API interactions.
-   **Database**: PostgreSQL with SQLAlchemy ORM for managing user data, chat logs, flowchart templates, and business account details.
    -   **Models**: User, ChatLog, FlowchartTemplate, BusinessAccount.
-   **Authentication**: Implements OAuth 2.0 with Meta (Facebook) as the provider, configured with specific scopes (`business_management`, `whatsapp_business_management`, `whatsapp_business_messaging`) for comprehensive WhatsApp Business API access.
-   **Session Management**: Configured with a secret key for secure user sessions.
-   **UI/UX**: Emphasis on a professional dark theme, conditional button displays based on authentication state, and an integrated alert system for user feedback.
-   **Technical Implementations**:
    -   **Flask Application Core**: Handles OAuth configuration, database integration, CORS support, and logging.
    -   **Data Flow**: Designed for user-initiated OAuth authentication, redirection to Meta, authorization, and subsequent token exchange (pending full implementation).
    -   **Flowchart Management**: Supports AI-generated conversation flowcharts, their persistence, and dynamic loading for conversational automation. Includes features for node editing, drag & drop, and real-time simulation.
    -   **WhatsApp Integration**: Built with production-ready webhook integration for live flowchart-driven conversations, chat logging, and smart replies using an LLM.
    -   **API Integration**: Core functionality revolves around API interactions for flowchart generation, saving, and testing.

## External Dependencies
The project integrates with the following external services and libraries:

-   **Python Packages**:
    -   `Flask`: Web framework.
    -   `Flask-CORS`: Cross-Origin Resource Sharing support.
    -   `SQLAlchemy`: ORM for database interaction.
-   **CDN Resources**:
    -   `Bootstrap`: UI framework (Replit-hosted dark theme variant).
    -   `Font Awesome`: Icon library.
-   **Third-Party Services**:
    -   **Meta for Developers**: OAuth provider and platform for WhatsApp Business API access.
    -   **Replit**: Hosting platform.
    -   **OpenRouter API**: For LLM integrations (e.g., `openai/gpt-4o-mini`) used in smart replies and AI flowchart generation.
    -   **PostgreSQL**: Database solution.