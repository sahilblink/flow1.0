
#!/usr/bin/env python3

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_analytics_table():
    """Check if analytics_data table exists in the database"""
    try:
        # Get database URL
        database_url = os.environ.get("DATABASE_URL")
        
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
            
        print(f"🔍 Checking database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # Create engine
        engine = create_engine(database_url)
        
        # Check if analytics_data table exists
        with engine.connect() as connection:
            # Get all table names
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            
            tables = [row[0] for row in result.fetchall()]
            
            print(f"📋 Found {len(tables)} tables in database:")
            for table in tables:
                status = "✅" if table == "analytics_data" else "📄"
                print(f"   {status} {table}")
            
            # Check specifically for analytics_data table
            if "analytics_data" in tables:
                print(f"\n✅ analytics_data table EXISTS!")
                
                # Get column information
                result = connection.execute(text("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns 
                    WHERE table_name = 'analytics_data'
                    ORDER BY ordinal_position
                """))
                
                columns = result.fetchall()
                print(f"\n📊 analytics_data table structure ({len(columns)} columns):")
                for col in columns:
                    nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                    default = f", DEFAULT: {col[3]}" if col[3] else ""
                    print(f"   • {col[0]:<15} | {col[1]:<15} | {nullable}{default}")
                
                # Check if there's any data
                result = connection.execute(text("SELECT COUNT(*) FROM analytics_data"))
                count = result.fetchone()[0]
                print(f"\n📈 analytics_data contains {count} records")
                
                return True
            else:
                print(f"\n❌ analytics_data table DOES NOT EXIST!")
                print(f"💡 The table may not have been created during database initialization")
                return False
                
    except Exception as e:
        print(f"❌ Error checking analytics_data table: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔍 === ANALYTICS TABLE CHECK ===")
    exists = check_analytics_table()
    print("================================")
    
    if exists:
        print("🎉 analytics_data table is ready for use!")
    else:
        print("⚠️  analytics_data table needs to be created")
        print("💡 You may need to run database migration or restart the app")
