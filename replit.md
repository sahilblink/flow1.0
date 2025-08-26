# WhatsApp Business OAuth Integration

## Overview
This project is a Flask-based web application designed to integrate with Meta's WhatsApp Business API via OAuth. Its primary purpose is to enable businesses to connect their WhatsApp Business accounts for automated messaging and customer management. The application aims to provide a streamlined interface for OAuth authentication, paving the way for advanced communication features and enhanced customer engagement.

## User Preferences
Preferred communication style: Simple, everyday language.

## Recent Changes (August 26, 2025)
- **✅ PASSWORD SYSTEM FIXED**: Resolved authentication issues by implementing clean pbkdf2:sha256 password hashing
- **🔧 Explicit Hash Method**: Updated `create_user()` and `migrate_user_to_pbkdf2()` to use `method='pbkdf2:sha256'` preventing Werkzeug from defaulting to scrypt
- **🚫 Removed Scrypt Verification**: Simplified password verification to only use Werkzeug's `check_password_hash()` - no complex scrypt handling
- **🔄 Legacy User Migration**: Added password reset system for users with old scrypt hashes to migrate to pbkdf2 format
- **📋 Clean User Creation**: New signups now correctly generate pbkdf2 hashes instead of being flagged as legacy accounts
- **🎯 CRITICAL OAUTH SESSION ISSUE RESOLVED**: Fixed Meta OAuth flow to preserve existing user sessions instead of creating new accounts
- **📊 Session Management Fixed**: When logged-in users connect WhatsApp Business, system now maintains original user session (e.g., sahil.pate.30@gmail.com stays logged in as sahil.pate.30@gmail.com, not user_3107...@meta.com)
- **🔗 MetaOAuthLink Table Created**: New table to track Meta account connections separately from main user records, preventing data pollution
- **✅ OAuth Link Testing Verified**: Comprehensive testing confirms session preservation works correctly - users remain logged in as their original account after Meta connection
- **🔄 Business Data Sync Enhanced**: Modified sync to use original user ID from session, ensuring WhatsApp data associates with correct user account
- **📱 Phone Number Sync Working**: Confirmed 3 out of 4 WABAs sync phone numbers correctly (1 WABA has no configured numbers)
- **🎨 FLOWCHART SYSTEM FULLY RESTORED**: Complete flowchart data imported from CSV backup - both Restaurant Booking and Interior Design flows now have full 6-node, 5-edge structures
- **🧹 JavaScript Cleanup Complete**: Removed obsolete template-based loading logic, eliminated misleading error messages, streamlined to use only API-based flowchart loading
- **✅ FLOWCHART RENDERING PERFECT**: Console confirms "All nodes rendered: 6/6 successful" and "Edges rendered: 5" - flowchart builder displays complete conversation workflows correctly

## System Architecture
The application employs a server-side rendered architecture using Flask for the backend and Jinja2 templates with Tailwind CSS for the frontend. Data persistence is managed via PostgreSQL with SQLAlchemy ORM. The core authentication mechanism utilizes the OAuth 2.0 flow with Meta's platform, including session management. The application features a base layout template with flash message support for user feedback. Key architectural decisions include:

-   **Frontend**: Jinja2 templates with Tailwind CSS for styling and responsive design.
-   **Backend**: Flask application responsible for routing, server-side template rendering, and API interactions.
-   **Database**: PostgreSQL with SQLAlchemy ORM for managing user data, chat logs, flowchart templates, and business account details.
    -   **Models**: UserDetails, ChatLog, FlowchartTemplate, BusinessAccount, BusinessManagerAccount, WhatsAppBusinessAccount, PhoneNumber, MetaOAuthLink.
-   **Authentication**: Implements OAuth 2.0 with Meta (Facebook) as the provider, configured with specific scopes (`business_management`, `whatsapp_business_management`, `whatsapp_business_messaging`) for comprehensive WhatsApp Business API access. Features session preservation - users maintain their original login identity when connecting Meta accounts.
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