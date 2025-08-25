
#!/usr/bin/env python3

import os
import sys
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_analytics_table():
    """Create the analytics_data table if it doesn't exist"""
    try:
        # Get database URL
        database_url = os.environ.get("DATABASE_URL")
        
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
            
        print(f"🔍 Connecting to database...")
        engine = create_engine(database_url)
        
        # SQL to create analytics_data table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS analytics_data (
            id SERIAL PRIMARY KEY,
            waba_id VARCHAR(100) NOT NULL,
            metric_name VARCHAR(100) NOT NULL,
            metric_value INTEGER NOT NULL,
            date DATE NOT NULL DEFAULT CURRENT_DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        with engine.connect() as connection:
            print("🔄 Creating analytics_data table...")
            connection.execute(text(create_table_sql))
            connection.commit()
            print("✅ analytics_data table created successfully!")
            
            # Verify the table was created
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'analytics_data'
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            if columns:
                print(f"\n📊 analytics_data table structure ({len(columns)} columns):")
                for col in columns:
                    nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                    default = f", DEFAULT: {col[3]}" if col[3] else ""
                    print(f"   • {col[0]:<15} | {col[1]:<15} | {nullable}{default}")
                
                # Check total table count
                result = connection.execute(text("""
                    SELECT COUNT(*) 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """))
                table_count = result.fetchone()[0]
                print(f"\n🎯 Database now has {table_count} tables total")
                
                return True
            else:
                print("❌ Table verification failed - analytics_data not found")
                return False
                
    except Exception as e:
        print(f"❌ Error creating analytics_data table: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔍 === ANALYTICS TABLE CREATION ===")
    success = create_analytics_table()
    print("====================================")
    
    if success:
        print("🎉 analytics_data table is now ready for use!")
    else:
        print("⚠️  Failed to create analytics_data table")
    
    sys.exit(0 if success else 1)
