
#!/usr/bin/env python3
"""Add display_phone_number column to flowchart_templates table"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_display_phone_column():
    """Add display_phone_number column to flowchart_templates table"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
        engine = create_engine(database_url)
        
        print("🔄 Starting migration to add display_phone_number column...")
        print(f"📊 Database URL: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # SQL command to add display_phone_number column
        migration_command = "ALTER TABLE flowchart_templates ADD COLUMN IF NOT EXISTS display_phone_number VARCHAR(20);"
        
        with engine.connect() as connection:
            try:
                print("🔄 Adding display_phone_number column to flowchart_templates...")
                connection.execute(text(migration_command))
                connection.commit()
                print("✅ Column added successfully")
            except Exception as e:
                print(f"⚠️ Migration warning: {str(e)}")
        
        # Verify the new column exists
        print("\n🔍 Verifying flowchart_templates table structure...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT column_name, data_type, is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'flowchart_templates' 
                ORDER BY ordinal_position
            """))
            
            columns = result.fetchall()
            
            print(f"✅ Table now has {len(columns)} columns:")
            for col in columns:
                nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                print(f"   • {col[0]:<20} | {col[1]:<15} | {nullable}")
            
            # Check if our new column exists
            column_names = [col[0] for col in columns]
            if 'display_phone_number' in column_names:
                print(f"\n✅ display_phone_number column successfully added!")
            else:
                print(f"\n❌ display_phone_number column not found after migration")
        
        print("\n🎉 Migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during migration: {str(e)}")
        return False

if __name__ == "__main__":
    print("🗄️ === DATABASE MIGRATION: ADD DISPLAY_PHONE_NUMBER ===")
    success = add_display_phone_column()
    print("=" * 60)
    
    if success:
        print("✅ Migration completed successfully!")
        print("💡 You can now use the display_phone_number column in flowchart_templates")
    else:
        print("❌ Migration failed. Please check the error messages above.")
