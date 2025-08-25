#!/usr/bin/env python3
import os
import sys

# Set the new token
new_token = "EAAGDxhDdaYYBPH4zZCPcdWZBRWLxMUUyeZCmWd5QMoMjwy9uyd3dvZBmZB3RuKlr24KAj2G2ZAOXrUtogxUs2WcFdYZBuMjBZAMw2xynYBfIjFLmncwv8Bt8VctCWNfIGVcruuhv9IDDJCQLa6zshWD9MHHxPOTiwj3xpjfSDewIZAorGIEZBuA59drh6WSujy"

# Update environment variable
os.environ['META_ACCESS_TOKEN'] = new_token

# Update the app.py file to use the new token by modifying the global variable
with open('app.py', 'r') as f:
    content = f.read()

# Replace the line that sets META_ACCESS_TOKEN
old_line = 'META_ACCESS_TOKEN = os.environ.get("META_ACCESS_TOKEN")'
new_line = f'META_ACCESS_TOKEN = "{new_token}"'

if old_line in content:
    content = content.replace(old_line, new_line)
    with open('app.py', 'w') as f:
        f.write(content)
    print("✓ Updated META_ACCESS_TOKEN in app.py")
else:
    print("✗ Could not find META_ACCESS_TOKEN line in app.py")

print(f"Token updated: {new_token[:20]}...{new_token[-20:]}")