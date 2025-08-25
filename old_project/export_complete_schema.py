
#!/usr/bin/env python3
"""
Export complete database schema for migration to another project
"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def export_complete_schema():
    """Export complete database schema as SQL statements"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print("📊 EXPORTING COMPLETE DATABASE SCHEMA")
        print("=" * 80)
        
        # Create output file
        with open('database_migration.sql', 'w') as f:
            f.write("-- Complete Database Schema Export\n")
            f.write("-- Generated for migration to new project\n\n")
            
            with engine.connect() as connection:
                # Get all table names
                result = connection.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    ORDER BY table_name;
                """))
                
                tables = [row[0] for row in result.fetchall()]
                print(f"📋 Found {len(tables)} tables to export")
                
                # Export each table's CREATE statement
                for i, table_name in enumerate(tables, 1):
                    print(f"🔄 Exporting {i}/{len(tables)}: {table_name}")
                    f.write(f"-- Table: {table_name}\n")
                    
                    # Get table structure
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
                    
                    # Generate CREATE TABLE statement
                    f.write(f"CREATE TABLE {table_name} (\n")
                    
                    column_definitions = []
                    for col in columns:
                        col_name = col[0]
                        col_type = col[1]
                        nullable = "" if col[2] == "YES" else " NOT NULL"
                        default = f" DEFAULT {col[3]}" if col[3] else ""
                        
                        # Handle specific data types
                        if col_type == 'character varying' and col[4]:
                            col_type = f"VARCHAR({col[4]})"
                        elif col_type == 'text':
                            col_type = "TEXT"
                        elif col_type == 'integer':
                            col_type = "INTEGER"
                        elif col_type == 'boolean':
                            col_type = "BOOLEAN"
                        elif col_type == 'timestamp without time zone':
                            col_type = "TIMESTAMP"
                        elif col_type == 'date':
                            col_type = "DATE"
                        elif col_type == 'numeric' and col[5]:
                            if col[6]:
                                col_type = f"NUMERIC({col[5]},{col[6]})"
                            else:
                                col_type = f"NUMERIC({col[5]})"
                        elif col_type == 'double precision':
                            col_type = "FLOAT"
                        elif col_type == 'uuid':
                            col_type = "UUID"
                        elif col_type == 'jsonb':
                            col_type = "JSONB"
                        
                        column_def = f"    {col_name} {col_type}{nullable}{default}"
                        column_definitions.append(column_def)
                    
                    f.write(",\n".join(column_definitions))
                    f.write("\n);\n\n")
                
                # Export Primary Keys
                print("🔑 Exporting primary keys...")
                f.write("-- PRIMARY KEY CONSTRAINTS\n")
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
                        tc.constraint_type = 'PRIMARY KEY'
                        AND tc.table_schema = 'public'
                    ORDER BY tc.table_name;
                """))
                
                pk_data = result.fetchall()
                for table, column, constraint in pk_data:
                    f.write(f"ALTER TABLE {table} ADD CONSTRAINT {constraint} PRIMARY KEY ({column});\n")
                f.write("\n")
                
                # Export Foreign Keys
                print("🔗 Exporting foreign keys...")
                f.write("-- FOREIGN KEY CONSTRAINTS\n")
                result = connection.execute(text("""
                    SELECT 
                        tc.table_name AS source_table, 
                        kcu.column_name AS source_column, 
                        ccu.table_name AS target_table,
                        ccu.column_name AS target_column,
                        tc.constraint_name
                    FROM 
                        information_schema.table_constraints AS tc 
                        JOIN information_schema.key_column_usage AS kcu
                          ON tc.constraint_name = kcu.constraint_name
                        JOIN information_schema.constraint_column_usage AS ccu
                          ON ccu.constraint_name = tc.constraint_name
                    WHERE 
                        tc.constraint_type = 'FOREIGN KEY'
                        AND tc.table_schema = 'public'
                    ORDER BY tc.table_name;
                """))
                
                fk_data = result.fetchall()
                for source_table, source_col, target_table, target_col, constraint in fk_data:
                    f.write(f"ALTER TABLE {source_table} ADD CONSTRAINT {constraint} ")
                    f.write(f"FOREIGN KEY ({source_col}) REFERENCES {target_table}({target_col});\n")
                f.write("\n")
                
                # Export Unique Constraints
                print("🎯 Exporting unique constraints...")
                f.write("-- UNIQUE CONSTRAINTS\n")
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
                    ORDER BY tc.table_name;
                """))
                
                unique_data = result.fetchall()
                for table, column, constraint in unique_data:
                    f.write(f"ALTER TABLE {table} ADD CONSTRAINT {constraint} UNIQUE ({column});\n")
                f.write("\n")
        
        # Also create a Python models export
        print("🐍 Creating Python models file...")
        with open('exported_models.py', 'w') as f:
            f.write('''from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

''')
            
            # Copy the current models.py content
            try:
                with open('models.py', 'r') as models_file:
                    models_content = models_file.read()
                    # Extract just the model classes (skip imports and db setup)
                    lines = models_content.split('\n')
                    in_class = False
                    for line in lines:
                        if line.startswith('class ') and '(db.Model)' in line:
                            in_class = True
                        elif line.startswith('class ') and in_class:
                            in_class = True
                        elif in_class and (line.startswith('from ') or line.startswith('import ') or 'db = SQLAlchemy' in line):
                            continue
                        elif in_class:
                            f.write(line + '\n')
            except:
                f.write("# Could not export models automatically\n")
                f.write("# Please copy your models manually from models.py\n")
        
        print("\n✅ Schema export completed!")
        print("📁 Files created:")
        print("   • database_migration.sql - Complete SQL schema")
        print("   • exported_models.py - Python SQLAlchemy models")
        
        engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Error exporting schema: {str(e)}")
        import traceback
        print(f"📋 Full traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = export_complete_schema()
    if success:
        print("\n🎉 Database schema export completed successfully!")
        print("\n📝 Next steps for migration:")
        print("   1. Copy database_migration.sql to your new project")
        print("   2. Copy exported_models.py to your new project")
        print("   3. Set up DATABASE_URL in new project")
        print("   4. Run the SQL file in your new database")
    else:
        print("\n❌ Schema export failed!")
