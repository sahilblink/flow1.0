
#!/usr/bin/env python3
"""
Performance optimization script for the Flask application
"""
import sqlite3
import os

def create_database_indexes():
    """Create indexes to speed up common queries"""
    db_path = os.environ.get('DATABASE_URL', 'sqlite:///app.db').replace('sqlite:///', '')
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create indexes for frequently queried columns
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);",
            "CREATE INDEX IF NOT EXISTS idx_chat_logs_user_id ON chat_logs(user_id);", 
            "CREATE INDEX IF NOT EXISTS idx_chat_logs_timestamp ON chat_logs(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_phone_numbers_waba_id ON phone_numbers(waba_id);",
            "CREATE INDEX IF NOT EXISTS idx_business_accounts_business_manager_id ON business_accounts(business_manager_id);",
            "CREATE INDEX IF NOT EXISTS idx_whatsapp_business_accounts_business_manager_id ON whatsapp_business_accounts(business_manager_id);",
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);"
        ]
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
                print(f"✅ Created index: {index_sql.split('idx_')[1].split(' ')[0] if 'idx_' in index_sql else 'unknown'}")
            except sqlite3.Error as e:
                print(f"❌ Failed to create index: {e}")
        
        conn.commit()
        conn.close()
        print("🚀 Database optimization complete!")
        
    except Exception as e:
        print(f"❌ Database optimization failed: {e}")

if __name__ == "__main__":
    create_database_indexes()
