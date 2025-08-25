
#!/usr/bin/env python3

import os
import sys
import psycopg2
from urllib.parse import urlparse

def create_templates_table():
    """Create the whatsapp_templates table"""
    try:
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        # Parse the database URL
        url_parts = urlparse(database_url)
        
        conn = psycopg2.connect(
            host=url_parts.hostname,
            port=url_parts.port,
            database=url_parts.path[1:],  # Remove leading slash
            user=url_parts.username,
            password=url_parts.password
        )
        
        cursor = conn.cursor()
        
        # Create whatsapp_templates table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS whatsapp_templates (
            id SERIAL PRIMARY KEY,
            template_id VARCHAR(100) NOT NULL,
            name VARCHAR(255) NOT NULL,
            category VARCHAR(50) DEFAULT 'MARKETING',
            language VARCHAR(10) DEFAULT 'en',
            status VARCHAR(50) DEFAULT 'PENDING',
            waba_id VARCHAR(100) NOT NULL,
            user_id VARCHAR(36) NOT NULL,
            components TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(template_id, waba_id)
        );
        """
        
        cursor.execute(create_table_sql)
        conn.commit()
        
        print("✅ Successfully created whatsapp_templates table")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error creating templates table: {str(e)}")
        return False

if __name__ == "__main__":
    success = create_templates_table()
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""
Script to create the whatsapp_templates table using SQLAlchemy
"""

import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import WhatsAppTemplate

def create_whatsapp_templates_table():
    """Create the whatsapp_templates table"""
    try:
        with app.app_context():
            print("🔄 Creating whatsapp_templates table...")
            
            # Create all tables (this will create only missing tables)
            db.create_all()
            
            # Verify that the table was created
            inspector = db.inspect(db.engine)
            existing_tables = inspector.get_table_names()
            
            if 'whatsapp_templates' in existing_tables:
                print("✅ whatsapp_templates table created")
                
                # Check columns in whatsapp_templates table
                template_columns = inspector.get_columns('whatsapp_templates')
                print(f"   Columns: {[col['name'] for col in template_columns]}")
                
                # Test the model by creating a sample record (without saving)
                sample_template = WhatsAppTemplate(
                    name="test_template",
                    category="MARKETING",
                    language="en",
                    status="PENDING",
                    components={"type": "TEXT", "text": "Hello World"},
                    user_id="test-user-id",
                    waba_id="test-waba-id"
                )
                
                print(f"✅ WhatsAppTemplate model test successful: {sample_template}")
                return True
            else:
                print("❌ whatsapp_templates table creation failed")
                return False
                
    except Exception as e:
        print(f"❌ Error creating whatsapp_templates table: {str(e)}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = create_whatsapp_templates_table()
    if success:
        print("\n🎉 WhatsApp templates table creation completed successfully!")
    else:
        print("\n❌ WhatsApp templates table creation failed!")
        sys.exit(1)
