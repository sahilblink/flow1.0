
#!/usr/bin/env python3
"""
Script to list all column names from the users table
"""

import os
from sqlalchemy import create_engine, text

def list_users_table_columns():
    """List all column names from the users table"""
    try:
        # Get database URL from environment
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
        engine = create_engine(database_url)
        
        print("🔍 Checking users table columns...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        with engine.connect() as connection:
            # Query to get column information
            if 'sqlite' in database_url:
                # SQLite query
                result = connection.execute(text("PRAGMA table_info(users)"))
                columns = result.fetchall()
                
                if columns:
                    print(f"\n📋 users table has {len(columns)} columns:")
                    print("-" * 50)
                    for col in columns:
                        # SQLite PRAGMA returns: (cid, name, type, notnull, dflt_value, pk)
                        col_name = col[1]
                        col_type = col[2]
                        nullable = "NOT NULL" if col[3] else "NULL"
                        is_pk = " (PRIMARY KEY)" if col[5] else ""
                        print(f"   • {col_name:<20} | {col_type:<15} | {nullable}{is_pk}")
                else:
                    print("❌ users table not found or has no columns")
            else:
                # PostgreSQL query
                result = connection.execute(text("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns 
                    WHERE table_name = 'users'
                    ORDER BY ordinal_position
                """))
                
                columns = result.fetchall()
                
                if columns:
                    print(f"\n📋 users table has {len(columns)} columns:")
                    print("-" * 60)
                    for col in columns:
                        col_name = col[0]
                        col_type = col[1]
                        nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                        default = f" DEFAULT: {col[3]}" if col[3] else ""
                        print(f"   • {col_name:<20} | {col_type:<15} | {nullable}{default}")
                else:
                    print("❌ users table not found or has no columns")
        
        engine.dispose()
        
    except Exception as e:
        print(f"❌ Error querying users table: {str(e)}")

if __name__ == "__main__":
    list_users_table_columns()
