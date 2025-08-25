
#!/usr/bin/env python3
"""
Cleanup script to remove orphaned WABA data not linked to the currently signed-in user
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def get_current_user_id():
    """Get the current user ID from environment or prompt"""
    # You can either set this as an environment variable or modify this function
    # to get it from your session storage
    user_id = input("Enter the current user ID (UUID) to preserve their data: ").strip()
    
    if not user_id:
        print("❌ No user ID provided. Exiting to prevent accidental data loss.")
        return None
    
    return user_id

def cleanup_orphaned_waba_data():
    """Remove WABA data not belonging to the current user"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        current_user_id = get_current_user_id()
        if not current_user_id:
            return False
        
        engine = create_engine(database_url)
        
        print(f"🔄 Starting cleanup of WABA data not belonging to user: {current_user_id}")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        with engine.connect() as connection:
            # Start transaction
            trans = connection.begin()
            
            try:
                # Step 1: Get counts before cleanup
                print("\n📊 Current data counts:")
                
                # Count business managers
                result = connection.execute(text("SELECT COUNT(*) FROM business_managers"))
                total_bm = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM business_managers WHERE user_id = :user_id"), {"user_id": current_user_id})
                user_bm = result.fetchone()[0]
                
                print(f"   Business Managers: {total_bm} total, {user_bm} for current user")
                
                # Count WABAs
                result = connection.execute(text("SELECT COUNT(*) FROM whatsapp_business_accounts"))
                total_waba = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM whatsapp_business_accounts WHERE user_id = :user_id"), {"user_id": current_user_id})
                user_waba = result.fetchone()[0]
                
                print(f"   WABA Accounts: {total_waba} total, {user_waba} for current user")
                
                # Count phone numbers
                result = connection.execute(text("SELECT COUNT(*) FROM phone_numbers"))
                total_phones = result.fetchone()[0]
                
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM phone_numbers p 
                    JOIN whatsapp_business_accounts w ON p.waba_internal_id = w.waba_internal_id 
                    WHERE w.user_id = :user_id
                """), {"user_id": current_user_id})
                user_phones = result.fetchone()[0]
                
                print(f"   Phone Numbers: {total_phones} total, {user_phones} for current user")
                
                # Confirm cleanup
                if total_bm == user_bm and total_waba == user_waba and total_phones == user_phones:
                    print("\n✅ All data already belongs to the current user. No cleanup needed.")
                    trans.rollback()
                    return True
                
                print(f"\n⚠️  This will DELETE {total_bm - user_bm} business managers, {total_waba - user_waba} WABAs, and {total_phones - user_phones} phone numbers.")
                confirm = input("Type 'DELETE' to confirm this cleanup operation: ").strip()
                
                if confirm != "DELETE":
                    print("❌ Cleanup cancelled by user")
                    trans.rollback()
                    return False
                
                # Step 2: Delete phone numbers not belonging to current user's WABAs
                print("\n🗑️  Step 1: Cleaning up phone numbers...")
                result = connection.execute(text("""
                    DELETE FROM phone_numbers 
                    WHERE waba_internal_id NOT IN (
                        SELECT waba_internal_id FROM whatsapp_business_accounts 
                        WHERE user_id = :user_id
                    )
                """), {"user_id": current_user_id})
                deleted_phones = result.rowcount
                print(f"   ✅ Deleted {deleted_phones} phone numbers")
                
                # Step 3: Delete WABAs not belonging to current user
                print("\n🗑️  Step 2: Cleaning up WABA accounts...")
                result = connection.execute(text("""
                    DELETE FROM whatsapp_business_accounts 
                    WHERE user_id != :user_id
                """), {"user_id": current_user_id})
                deleted_wabas = result.rowcount
                print(f"   ✅ Deleted {deleted_wabas} WABA accounts")
                
                # Step 4: Delete business managers not belonging to current user
                print("\n🗑️  Step 3: Cleaning up business managers...")
                result = connection.execute(text("""
                    DELETE FROM business_managers 
                    WHERE user_id != :user_id
                """), {"user_id": current_user_id})
                deleted_bms = result.rowcount
                print(f"   ✅ Deleted {deleted_bms} business managers")
                
                # Step 5: Clean up related data
                print("\n🗑️  Step 4: Cleaning up related data...")
                
                # Clean up flowchart templates not belonging to current user
                result = connection.execute(text("""
                    DELETE FROM flowchart_templates 
                    WHERE user_id IS NOT NULL AND user_id != :user_id
                """), {"user_id": current_user_id})
                deleted_flowcharts = result.rowcount
                print(f"   ✅ Deleted {deleted_flowcharts} flowchart templates")
                
                # Clean up user sessions not belonging to current user
                result = connection.execute(text("""
                    DELETE FROM user_sessions 
                    WHERE waba_id NOT IN (
                        SELECT waba_id FROM whatsapp_business_accounts 
                        WHERE user_id = :user_id
                    ) AND waba_id IS NOT NULL
                """), {"user_id": current_user_id})
                deleted_sessions = result.rowcount
                print(f"   ✅ Deleted {deleted_sessions} user sessions")
                
                # Clean up chat logs not belonging to current user's WABAs
                result = connection.execute(text("""
                    DELETE FROM chat_logs 
                    WHERE waba_id NOT IN (
                        SELECT waba_id FROM whatsapp_business_accounts 
                        WHERE user_id = :user_id
                    ) AND waba_id IS NOT NULL
                """), {"user_id": current_user_id})
                deleted_chats = result.rowcount
                print(f"   ✅ Deleted {deleted_chats} chat log entries")
                
                # Commit the transaction
                trans.commit()
                
                # Step 6: Show final counts
                print("\n📊 Final data counts:")
                
                result = connection.execute(text("SELECT COUNT(*) FROM business_managers"))
                final_bm = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM whatsapp_business_accounts"))
                final_waba = result.fetchone()[0]
                
                result = connection.execute(text("SELECT COUNT(*) FROM phone_numbers"))
                final_phones = result.fetchone()[0]
                
                print(f"   Business Managers: {final_bm}")
                print(f"   WABA Accounts: {final_waba}")
                print(f"   Phone Numbers: {final_phones}")
                
                print(f"\n🎉 Cleanup completed successfully!")
                print(f"   📊 Summary:")
                print(f"      - Deleted {deleted_bms} business managers")
                print(f"      - Deleted {deleted_wabas} WABA accounts")
                print(f"      - Deleted {deleted_phones} phone numbers")
                print(f"      - Deleted {deleted_flowcharts} flowchart templates")
                print(f"      - Deleted {deleted_sessions} user sessions")
                print(f"      - Deleted {deleted_chats} chat log entries")
                
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Error during cleanup: {str(e)}")
                return False
        
    except Exception as e:
        print(f"❌ Database connection error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🧹 WABA Data Cleanup Tool")
    print("=" * 50)
    print("This tool will remove all WABA-related data that doesn't belong to the specified user.")
    print("⚠️  WARNING: This operation cannot be undone!")
    print()
    
    if cleanup_orphaned_waba_data():
        print("✅ Cleanup completed successfully")
        sys.exit(0)
    else:
        print("❌ Cleanup failed")
        sys.exit(1)
#!/usr/bin/env python3
"""
Cleanup script to remove WhatsApp Business Account data that doesn't belong to the current user
"""

import os
import sys
import uuid
from datetime import datetime
from flask import Flask, session
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def cleanup_orphaned_waba_data(current_user_id=None):
    """
    Delete all WABA records where user_id is NULL or not equal to current user
    
    Args:
        current_user_id (str): UUID string of the current user, or None to get from session
    """
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        engine = create_engine(database_url)
        
        print("🔄 Starting WABA data cleanup...")
        print(f"📊 Database: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # If no user_id provided, try to get from Flask session (if available)
        if current_user_id is None:
            try:
                # This would only work if we're running within Flask context
                from app import app
                with app.app_context():
                    if 'user_id' in session:
                        current_user_id = session['user_id']
                        print(f"✅ Using user_id from session: {current_user_id}")
                    else:
                        print("⚠️ No user_id in session and none provided")
                        return False
            except:
                print("⚠️ Cannot access Flask session context")
                print("💡 Please provide user_id as parameter or run from Flask context")
                return False
        
        if not current_user_id:
            print("❌ No user_id provided")
            return False
        
        # Validate UUID format
        try:
            user_uuid = uuid.UUID(current_user_id)
            current_user_id = str(user_uuid)  # Normalize format
        except (ValueError, TypeError):
            print(f"❌ Invalid user_id format: {current_user_id}")
            return False
        
        print(f"🎯 Keeping data for user: {current_user_id}")
        
        with engine.connect() as connection:
            # Start transaction
            trans = connection.begin()
            
            try:
                # First, count records to be deleted
                count_query = text("""
                    SELECT COUNT(*) as total_count,
                           COUNT(CASE WHEN user_id IS NULL THEN 1 END) as null_count,
                           COUNT(CASE WHEN user_id != :user_id THEN 1 END) as other_user_count
                    FROM whatsapp_business_accounts 
                    WHERE user_id IS NULL OR user_id != :user_id
                """)
                
                count_result = connection.execute(count_query, {'user_id': current_user_id})
                counts = count_result.fetchone()
                
                print(f"📊 Found {counts.total_count} WABA records to delete:")
                print(f"   - {counts.null_count} with NULL user_id")
                print(f"   - {counts.other_user_count} belonging to other users")
                
                if counts.total_count == 0:
                    print("✅ No orphaned WABA data found - database is clean!")
                    trans.rollback()
                    return True
                
                # Delete phone_numbers first (foreign key constraint)
                phone_delete_query = text("""
                    DELETE FROM phone_numbers 
                    WHERE waba_id IN (
                        SELECT waba_id 
                        FROM whatsapp_business_accounts 
                        WHERE user_id IS NULL OR user_id != :user_id
                    )
                """)
                
                phone_result = connection.execute(phone_delete_query, {'user_id': current_user_id})
                deleted_phones = phone_result.rowcount
                print(f"🔄 Deleted {deleted_phones} associated phone numbers")
                
                # Delete WhatsApp Business Accounts
                waba_delete_query = text("""
                    DELETE FROM whatsapp_business_accounts 
                    WHERE user_id IS NULL OR user_id != :user_id
                """)
                
                waba_result = connection.execute(waba_delete_query, {'user_id': current_user_id})
                deleted_wabas = waba_result.rowcount
                print(f"🔄 Deleted {deleted_wabas} WABA records")
                
                # Delete Business Manager accounts that no longer have WABAs
                bm_delete_query = text("""
                    DELETE FROM business_managers 
                    WHERE user_id != :user_id 
                    OR id NOT IN (
                        SELECT DISTINCT business_manager_id 
                        FROM whatsapp_business_accounts 
                        WHERE business_manager_id IS NOT NULL
                    )
                """)
                
                bm_result = connection.execute(bm_delete_query, {'user_id': current_user_id})
                deleted_bms = bm_result.rowcount
                print(f"🔄 Deleted {deleted_bms} orphaned Business Manager records")
                
                # Commit the transaction
                trans.commit()
                
                print(f"\n✅ Cleanup completed successfully!")
                print(f"📊 Summary:")
                print(f"   - {deleted_wabas} WABA records deleted")
                print(f"   - {deleted_phones} phone numbers deleted")
                print(f"   - {deleted_bms} Business Manager records deleted")
                print(f"🎯 Ready for fresh OAuth sync for user {current_user_id}")
                
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Error during cleanup: {str(e)}")
                return False
        
    except Exception as e:
        print(f"❌ Database connection error: {str(e)}")
        return False

def main():
    """Main function for command line usage"""
    if len(sys.argv) > 1:
        user_id = sys.argv[1]
        print(f"🔧 Using user_id from command line: {user_id}")
        success = cleanup_orphaned_waba_data(user_id)
    else:
        print("🔧 Attempting to get user_id from Flask session...")
        success = cleanup_orphaned_waba_data()
    
    if success:
        print("\n🎉 Database cleanup completed successfully!")
        print("💡 You can now re-authenticate via Meta OAuth to fetch fresh WABA data.")
    else:
        print("\n❌ Database cleanup failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
