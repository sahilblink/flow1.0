# Gunicorn configuration for Replit deployment
import os

# Get port from environment variable or default to 5000
port = int(os.environ.get('PORT', 5000))

# Bind to all interfaces on the specified port
bind = f"0.0.0.0:{port}"

# Worker configuration
workers = 1
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Process naming
proc_name = "blink-ai"

# Reload on code changes (useful for development)
reload = True

# Preload app for better performance
preload_app = True

# Maximum number of requests a worker will process before restarting
max_requests = 1000
max_requests_jitter = 50

# Security
limit_request_line = 4094
limit_request_fields = 100
limit_request_field_size = 8190