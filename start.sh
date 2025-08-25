
#!/bin/bash

echo "Starting WhatsApp Business Flask Application..."

# Install dependencies if needed
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Set environment variables
export PORT=5000
export FLASK_ENV=development
export FLASK_DEBUG=1

# Start the Flask application
echo "Starting Flask server on port 5000..."
python3 app.py
