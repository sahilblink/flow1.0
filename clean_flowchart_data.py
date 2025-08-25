
#!/usr/bin/env python3
"""
Clean up script to remove old flowchart data with test email IDs
Solution 1: Clean Deletion - Remove all flowchart_templates records with old test email addresses
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def get_current_user_details():
    """Get current user details from environment or prompt"""
    # Try to get from environment first (you can set these as env vars)
    user_id = os.environ.get('CURRENT_USER_ID')
    user_email = os.environ.get('CURRENT_USER_EMAIL')
    
    if not user_id or not user_email:
        print("Enter your current user details to preserve your data:")
        user_id = input("Current User ID (UUID): ").strip()
        user_email = input("Current User Email: ").strip()
    
    if not user_id or not user_email:
        print("❌ User details are required to prevent accidental data loss.")
        return None, None
    
    return user_id, user_email

def clean_flowchart_data():
    """Remove old flowchart data with test email IDs"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        current_user_id, current_user_email = get_current_user_details()
        if not current_user_id or not current_user_email:
            return False
        
        engine = create_engine(database_url)
        
        print(f"🔄 Starting flowchart data cleanup...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        print(f"🎯 Preserving data for: {current_user_email} (ID: {current_user_id})")
        
        with engine.connect() as connection:
            # Start transaction
            trans = connection.begin()
            
            try:
                # Step 1: Get counts before cleanup
                print("\n📊 Current flowchart data counts:")
                
                # Count total flowchart templates
                result = connection.execute(text("SELECT COUNT(*) FROM flowchart_templates"))
                total_flowcharts = result.fetchone()[0]
                
                # Count flowcharts for current user (by user_id)
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM flowchart_templates 
                    WHERE user_id = :user_id
                """), {"user_id": current_user_id})
                user_id_flowcharts = result.fetchone()[0]
                
                # Count flowcharts for current user (by email)
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM flowchart_templates 
                    WHERE user_email = :user_email
                """), {"user_email": current_user_email})
                user_email_flowcharts = result.fetchone()[0]
                
                # Count total to be preserved (either user_id OR user_email match)
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM flowchart_templates 
                    WHERE user_id = :user_id OR user_email = :user_email
                """), {"user_id": current_user_id, "user_email": current_user_email})
                total_to_preserve = result.fetchone()[0]
                
                print(f"   Total flowchart templates: {total_flowcharts}")
                print(f"   For current user_id: {user_id_flowcharts}")
                print(f"   For current user_email: {user_email_flowcharts}")
                print(f"   Total to preserve: {total_to_preserve}")
                print(f"   To be deleted: {total_flowcharts - total_to_preserve}")
                
                # Show sample records to be deleted
                print("\n🔍 Sample records to be deleted:")
                result = connection.execute(text("""
                    SELECT id, user_email, name, created_at 
                    FROM flowchart_templates 
                    WHERE user_id != :user_id AND user_email != :user_email
                    ORDER BY created_at DESC 
                    LIMIT 5
                """), {"user_id": current_user_id, "user_email": current_user_email})
                
                sample_records = result.fetchall()
                for record in sample_records:
                    print(f"   - ID: {record[0][:8]}..., Email: {record[1]}, Name: {record[2]}, Created: {record[3]}")
                
                if total_flowcharts == total_to_preserve:
                    print("\n✅ All flowchart data already belongs to the current user. No cleanup needed.")
                    trans.rollback()
                    return True
                
                # Confirm cleanup
                print(f"\n⚠️  This will DELETE {total_flowcharts - total_to_preserve} flowchart templates with old test email IDs.")
                print("This action cannot be undone!")
                confirm = input("Type 'DELETE' to confirm this cleanup operation: ").strip()
                
                if confirm != "DELETE":
                    print("❌ Cleanup cancelled by user")
                    trans.rollback()
                    return False
                
                # Step 2: Delete related data first (foreign key constraints)
                print("\n🗑️  Step 1: Cleaning up related test pathway chat logs...")
                result = connection.execute(text("""
                    DELETE FROM test_pathway_chat_logs 
                    WHERE flowchart_id NOT IN (
                        SELECT id FROM flowchart_templates 
                        WHERE user_id = :user_id OR user_email = :user_email
                    )
                """), {"user_id": current_user_id, "user_email": current_user_email})
                deleted_chat_logs = result.rowcount
                print(f"   ✅ Deleted {deleted_chat_logs} test pathway chat logs")
                
                print("\n🗑️  Step 2: Cleaning up related user sessions...")
                result = connection.execute(text("""
                    DELETE FROM user_sessions 
                    WHERE flowchart_id NOT IN (
                        SELECT id FROM flowchart_templates 
                        WHERE user_id = :user_id OR user_email = :user_email
                    )
                """), {"user_id": current_user_id, "user_email": current_user_email})
                deleted_sessions = result.rowcount
                print(f"   ✅ Deleted {deleted_sessions} user sessions")
                
                # Step 3: Delete flowchart templates with old test emails
                print("\n🗑️  Step 3: Cleaning up flowchart templates...")
                result = connection.execute(text("""
                    DELETE FROM flowchart_templates 
                    WHERE user_id != :user_id AND user_email != :user_email
                """), {"user_id": current_user_id, "user_email": current_user_email})
                deleted_flowcharts = result.rowcount
                print(f"   ✅ Deleted {deleted_flowcharts} flowchart templates")
                
                # Commit the transaction
                trans.commit()
                
                # Step 4: Show final counts
                print("\n📊 Final flowchart data counts:")
                
                result = connection.execute(text("SELECT COUNT(*) FROM flowchart_templates"))
                final_flowcharts = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM test_pathway_chat_logs"))
                final_chat_logs = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM user_sessions"))
                final_sessions = result.fetchone()[0]
                
                print(f"   Flowchart templates: {final_flowcharts}")
                print(f"   Test pathway chat logs: {final_chat_logs}")
                print(f"   User sessions: {final_sessions}")
                
                print(f"\n🎉 Cleanup completed successfully!")
                print(f"   📊 Summary:")
                print(f"      - Deleted {deleted_flowcharts} flowchart templates")
                print(f"      - Deleted {deleted_chat_logs} test pathway chat logs")
                print(f"      - Deleted {deleted_sessions} user sessions")
                print(f"   🎯 Your flowchart data is now clean and ready for use!")
                
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Error during cleanup: {str(e)}")
                return False
        
    except Exception as e:
        print(f"❌ Database connection error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🧹 Flowchart Data Cleanup Tool - Solution 1: Clean Deletion")
    print("=" * 60)
    print("This tool will remove all flowchart data with old test email IDs.")
    print("Only flowcharts belonging to your current user account will be preserved.")
    print("⚠️  WARNING: This operation cannot be undone!")
    print()
    
    if clean_flowchart_data():
        print("✅ Cleanup completed successfully")
        print("💡 You now have a clean database with only your real flowchart data.")
        sys.exit(0)
    else:
        print("❌ Cleanup failed")
        sys.exit(1)
