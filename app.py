import os
import logging
from flask import Flask, render_template

# Configure logging for debugging
logging.basicConfig(level=logging.DEBUG)

# Create the Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

@app.route('/')
def index():
    """Serve the main Hello World page"""
    return render_template('index.html')

@app.route('/api/hello')
def hello_api():
    """Simple API endpoint that returns Hello World message"""
    return {'message': 'Hello World from Flask API!', 'status': 'success'}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
