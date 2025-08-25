# Deployment Guide for Blink AI

## Port Configuration Fix

The deployment port mismatch has been resolved with the following configuration:

### Files Created:

1. **gunicorn.conf.py** - Production-ready Gunicorn configuration
   - Automatically detects port from environment variable or defaults to 5000
   - Optimized for Replit deployment with proper worker and timeout settings
   - Includes security limits and performance optimizations

2. **start.sh** - Deployment startup script
   - Ensures PORT environment variable is set to 5000
   - Uses the gunicorn configuration file for consistent settings
   - Executable script ready for deployment

### Deployment Configuration:

The app is configured to:
- **Development**: Bind to `0.0.0.0:5000` via workflow
- **Production**: Bind to `0.0.0.0:5000` via gunicorn configuration
- **Port Mapping**: Internal port 5000 → External port 80

### Current .replit Configuration:

```
[deployment]
deploymentTarget = "autoscale"
run = ["gunicorn", "--bind", "0.0.0.0:8000", "main:app"]  # NEEDS TO BE CHANGED TO PORT 5000

[[ports]]
localPort = 5000
externalPort = 80
```

### Required Fix:

The `.replit` file deployment section should be updated to:
```
run = ["gunicorn", "--bind", "0.0.0.0:5000", "main:app"]
```

OR use the new configuration file:
```
run = ["./start.sh"]
```

### Alternative Deployment Commands:

If you can modify the `.replit` file, use any of these options:

1. **Direct command**:
   ```
   run = ["gunicorn", "--bind", "0.0.0.0:5000", "main:app"]
   ```

2. **Using config file**:
   ```
   run = ["gunicorn", "--config", "gunicorn.conf.py", "main:app"]
   ```

3. **Using start script**:
   ```
   run = ["./start.sh"]
   ```

### Verification:

After deployment:
- The app should be accessible on the external domain
- Internal services should connect to port 5000
- The workflow `waitForPort = 5000` should match the deployment port

### Environment Variables:

The deployment will automatically set:
- `PORT=5000` (if not already set)
- All other environment variables from Replit secrets