
#!/usr/bin/env python3
"""
Create broadcasts table for storing broadcast campaigns.
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def create_broadcasts_table():
    """Create the broadcasts table."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL environment variable not set")
        return False

    try:
        engine = create_engine(database_url)
        
        # Create broadcasts table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS broadcasts (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            description TEXT,
            status VARCHAR(50) DEFAULT 'draft',
            templates JSON,
            user_id VARCHAR(36) NOT NULL,
            waba_id VARCHAR(100) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            scheduled_at TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES user_details(id)
        );
        """
        
        with engine.connect() as conn:
            conn.execute(text(create_table_sql))
            conn.commit()
            print("✅ Successfully created broadcasts table")

        # Create index for better query performance
        index_sql = """
        CREATE INDEX IF NOT EXISTS idx_broadcasts_user_waba 
        ON broadcasts(user_id, waba_id);
        """
        
        with engine.connect() as conn:
            conn.execute(text(index_sql))
            conn.commit()
            print("✅ Successfully created broadcasts index")

        return True

    except SQLAlchemyError as e:
        print(f"❌ Database error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Creating broadcasts table...")
    success = create_broadcasts_table()
    if success:
        print("✅ Broadcasts table creation completed successfully")
        sys.exit(0)
    else:
        print("❌ Failed to create broadcasts table")
        sys.exit(1)
