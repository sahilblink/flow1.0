"""
Application Entry Point
Uses Flask app factory pattern with modular blueprints
"""
import os
import logging
from app import create_app

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app using app factory
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
