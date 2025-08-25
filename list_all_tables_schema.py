
#!/usr/bin/env python3
"""
List all database tables with their column names and data types
"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def list_all_tables_schema():
    """List all tables with their column names and data types"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print("📊 DATABASE SCHEMA - ALL TABLES")
        print("=" * 80)
        
        # Get all table names
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result.fetchall()]
            print(f"📋 Found {len(tables)} tables in database:")
            print(f"   {', '.join(tables)}")
            print()
            
            # Check each table's columns
            for i, table_name in enumerate(tables, 1):
                print(f"🔍 {i}/{len(tables)}: TABLE '{table_name.upper()}'")
                print("-" * 70)
                
                result = connection.execute(text(f"""
                    SELECT 
                        column_name, 
                        data_type, 
                        is_nullable, 
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale
                    FROM information_schema.columns 
                    WHERE table_name = '{table_name}'
                    ORDER BY ordinal_position;
                """))
                
                columns = result.fetchall()
                
                if columns:
                    print(f"   📊 {len(columns)} columns:")
                    print(f"   {'COLUMN NAME':<25} | {'DATA TYPE':<20} | {'NULLABLE':<8} | {'DEFAULT':<15}")
                    print(f"   {'-'*25} | {'-'*20} | {'-'*8} | {'-'*15}")
                    
                    for col in columns:
                        col_name = col[0]
                        col_type = col[1]
                        nullable = "YES" if col[2] == "YES" else "NO"
                        default = str(col[3])[:15] if col[3] else "None"
                        
                        # Add length info for varchar/character types
                        if col[4] and col_type in ['character varying', 'varchar', 'character']:
                            col_type = f"{col_type}({col[4]})"
                        
                        # Add precision/scale for numeric types
                        if col[5] and col_type in ['numeric', 'decimal']:
                            if col[6]:
                                col_type = f"{col_type}({col[5]},{col[6]})"
                            else:
                                col_type = f"{col_type}({col[5]})"
                        
                        print(f"   {col_name:<25} | {col_type:<20} | {nullable:<8} | {default:<15}")
                
                else:
                    print(f"   ❌ No columns found for table '{table_name}'")
                
                print()
        
        # Get primary keys
        print("🔑 PRIMARY KEYS")
        print("=" * 50)
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT 
                    tc.table_name, 
                    kcu.column_name
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                WHERE 
                    tc.constraint_type = 'PRIMARY KEY'
                    AND tc.table_schema = 'public'
                ORDER BY tc.table_name, kcu.column_name;
            """))
            
            pk_data = result.fetchall()
            
            if pk_data:
                for table, column in pk_data:
                    print(f"   {table:<30} | {column}")
            else:
                print("   No primary keys found")
        
        print()
        
        # Get foreign keys
        print("🔗 FOREIGN KEY RELATIONSHIPS")
        print("=" * 80)
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT 
                    tc.table_name AS source_table, 
                    kcu.column_name AS source_column, 
                    ccu.table_name AS target_table,
                    ccu.column_name AS target_column 
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                WHERE 
                    tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = 'public'
                ORDER BY tc.table_name, kcu.column_name;
            """))
            
            fk_data = result.fetchall()
            
            if fk_data:
                print(f"   {'SOURCE TABLE':<25} | {'SOURCE COLUMN':<20} | {'TARGET TABLE':<25} | {'TARGET COLUMN'}")
                print(f"   {'-'*25} | {'-'*20} | {'-'*25} | {'-'*15}")
                for source_table, source_col, target_table, target_col in fk_data:
                    print(f"   {source_table:<25} | {source_col:<20} | {target_table:<25} | {target_col}")
            else:
                print("   No foreign key relationships found")
        
        print()
        
        # Get unique constraints
        print("🎯 UNIQUE CONSTRAINTS")
        print("=" * 50)
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT 
                    tc.table_name, 
                    kcu.column_name,
                    tc.constraint_name
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                WHERE 
                    tc.constraint_type = 'UNIQUE'
                    AND tc.table_schema = 'public'
                ORDER BY tc.table_name, kcu.column_name;
            """))
            
            unique_data = result.fetchall()
            
            if unique_data:
                for table, column, constraint in unique_data:
                    print(f"   {table:<30} | {column:<20} | {constraint}")
            else:
                print("   No unique constraints found")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Error listing database schema: {str(e)}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = list_all_tables_schema()
    if success:
        print("\n✅ Database schema listing completed!")
    else:
        print("\n❌ Database schema listing failed!")
