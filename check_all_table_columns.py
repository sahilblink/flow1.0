
#!/usr/bin/env python3
"""
Check and verify all column names for all tables in the database
"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_all_table_columns():
    """Check and verify all column names for all tables"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print("🔍 Checking All Database Table Columns")
        print("=" * 70)
        
        # Get all table names
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result.fetchall()]
            print(f"📊 Found {len(tables)} tables in database")
            print(f"📋 Tables: {', '.join(tables)}")
            print()
            
            # Check each table's columns
            for i, table_name in enumerate(tables, 1):
                print(f"🔍 {i}/{len(tables)}: Checking table '{table_name}'")
                print("-" * 60)
                
                result = connection.execute(text(f"""
                    SELECT 
                        column_name, 
                        data_type, 
                        is_nullable, 
                        column_default,
                        character_maximum_length
                    FROM information_schema.columns 
                    WHERE table_name = '{table_name}'
                    ORDER BY ordinal_position;
                """))
                
                columns = result.fetchall()
                
                if columns:
                    print(f"   📋 {len(columns)} columns found:")
                    for col in columns:
                        col_name = col[0]
                        col_type = col[1]
                        nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                        default = f" DEFAULT: {col[3]}" if col[3] else ""
                        max_length = f"({col[4]})" if col[4] and col[1] in ['character varying', 'varchar'] else ""
                        
                        print(f"      • {col_name:<25} | {col_type}{max_length:<20} | {nullable}{default}")
                    
                    # Highlight user-related columns
                    user_columns = [col[0] for col in columns if 'user' in col[0].lower()]
                    if user_columns:
                        print(f"   🎯 User-related columns: {', '.join(user_columns)}")
                    
                else:
                    print(f"   ❌ No columns found for table '{table_name}'")
                
                print()
        
        # Special focus on key tables with user relationships
        print("🎯 Focus: Key Tables with User Relationships")
        print("=" * 70)
        
        key_tables = [
            'user_details',
            'whatsapp_business_accounts', 
            'business_managers',
            'flowchart_templates',
            'data_sync_logs'
        ]
        
        with engine.connect() as connection:
            for table_name in key_tables:
                if table_name in tables:
                    print(f"🔍 {table_name.upper()}")
                    print("-" * 40)
                    
                    result = connection.execute(text(f"""
                        SELECT 
                            column_name, 
                            data_type, 
                            is_nullable,
                            character_maximum_length
                        FROM information_schema.columns 
                        WHERE table_name = '{table_name}'
                        AND (column_name LIKE '%user%' OR column_name LIKE '%id%')
                        ORDER BY ordinal_position;
                    """))
                    
                    columns = result.fetchall()
                    for col in columns:
                        col_name = col[0]
                        col_type = col[1]
                        nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                        max_length = f"({col[3]})" if col[3] and col[1] in ['character varying', 'varchar'] else ""
                        
                        # Highlight important columns
                        if 'user' in col_name.lower():
                            print(f"   🔑 {col_name:<20} | {col_type}{max_length:<15} | {nullable}")
                        else:
                            print(f"      {col_name:<20} | {col_type}{max_length:<15} | {nullable}")
                    print()
        
        # Check foreign key relationships
        print("🔗 Foreign Key Relationships")
        print("=" * 70)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT 
                    tc.table_name, 
                    kcu.column_name, 
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name 
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                WHERE constraint_type = 'FOREIGN KEY'
                ORDER BY tc.table_name, kcu.column_name;
            """))
            
            relationships = result.fetchall()
            
            if relationships:
                print(f"📋 Found {len(relationships)} foreign key relationships:")
                for rel in relationships:
                    print(f"   {rel[0]}.{rel[1]} → {rel[2]}.{rel[3]}")
                
                # Focus on user-related foreign keys
                user_fks = [rel for rel in relationships if 'user' in rel[1].lower()]
                if user_fks:
                    print(f"\n🎯 User-related foreign keys ({len(user_fks)}):")
                    for rel in user_fks:
                        print(f"   🔑 {rel[0]}.{rel[1]} → {rel[2]}.{rel[3]}")
            else:
                print("❌ No foreign key relationships found")
        
        # Check for any remaining user_uuid columns
        print("\n⚠️  Checking for any remaining user_uuid columns")
        print("-" * 50)
        
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name, column_name 
                FROM information_schema.columns 
                WHERE column_name = 'user_uuid'
                ORDER BY table_name;
            """))
            
            uuid_columns = result.fetchall()
            
            if uuid_columns:
                print("❌ Found remaining user_uuid columns:")
                for col in uuid_columns:
                    print(f"   • {col[0]}.{col[1]}")
            else:
                print("✅ No user_uuid columns found - migration successful!")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Error checking table columns: {str(e)}")
        return False

if __name__ == "__main__":
    success = check_all_table_columns()
    if success:
        print("\n✅ Database column verification completed!")
    else:
        print("\n❌ Database column verification failed!")
