
#!/usr/bin/env python3
"""
Create a complete migration package with all necessary files
"""

import os
import shutil
import json
from datetime import datetime

def create_migration_package():
    """Create a complete migration package"""
    package_name = f"migration_package_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    try:
        # Create package directory
        os.makedirs(package_name, exist_ok=True)
        
        print(f"📦 Creating migration package: {package_name}")
        
        # Copy essential files
        files_to_copy = [
            'models.py',
            'requirements.txt',
            '.env.example',
            'app.py'
        ]
        
        for file in files_to_copy:
            if os.path.exists(file):
                shutil.copy2(file, package_name)
                print(f"✅ Copied {file}")
        
        # Create setup instructions
        with open(f"{package_name}/MIGRATION_INSTRUCTIONS.md", 'w') as f:
            f.write("""# Database Migration Instructions

## Files Included:
- `database_migration.sql` - Complete database schema
- `exported_models.py` - SQLAlchemy models
- `models.py` - Original models file
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variables template
- `app.py` - Main application file

## Migration Steps:

### 1. Set up new Replit project
1. Create new Replit project
2. Set up PostgreSQL database (Database tab → Create database)

### 2. Copy files
1. Upload all files from this package to your new project
2. Copy `.env.example` to `.env` and update DATABASE_URL

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run database migration
```bash
# Apply the schema
psql $DATABASE_URL -f database_migration.sql

# Verify migration
python3 list_all_tables_schema.py
```

### 5. Start your application
```bash
python3 app.py
```

## Notes:
- Make sure to update your environment variables
- Test all functionality after migration
- Consider data export/import if you need existing data
""")
        
        print(f"📋 Created migration instructions")
        print(f"\n🎉 Migration package created: {package_name}/")
        print(f"📁 Next: Run export_complete_schema.py to generate SQL files")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating migration package: {str(e)}")
        return False

if __name__ == "__main__":
    create_migration_package()
