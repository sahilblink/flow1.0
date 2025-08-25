"""
Modern Modular Flask Application
Replaces the old 6,952-line monolithic app.py with clean modular architecture

This file serves as a compatibility bridge for any imports that expect 'app' from app.py
The actual application logic is now organized in the app/ directory with blueprints:
- app/auth/ - Authentication & OAuth
- app/whatsapp/ - WhatsApp Business API  
- app/flowcharts/ - AI flowchart generation
- app/analytics/ - Dashboard & reporting
- app/main/ - Core routes
"""
import os
import logging

# Import the modular app factory
from app import create_app

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app using the new modular structure
app = create_app()

# Log the successful migration
app.logger.info("✅ Modular Flask App Loaded Successfully!")
app.logger.info("📂 Old monolithic app.py (6,952 lines) replaced with modular architecture")
app.logger.info("🚀 App modules: auth, whatsapp, flowcharts, analytics, main")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)