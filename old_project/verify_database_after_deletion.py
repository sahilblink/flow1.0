
#!/usr/bin/env python3
"""
Verify database state after manual record deletions and clean up any issues
"""

import os
import sys
from sqlalchemy import create_engine, text
from datetime import datetime

def verify_database_state():
    """Check database consistency after manual deletions"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False
        
        engine = create_engine(database_url)
        
        print("🔍 Verifying database state after manual deletions...")
        print("=" * 60)
        
        with engine.connect() as connection:
            
            # Check core tables counts
            print("\n📊 Current table record counts:")
            tables_to_check = [
                'user_details',
                'business_managers', 
                'whatsapp_business_accounts',
                'phone_numbers',
                'flowchart_templates',
                'chat_logs',
                'whatsapp_templates',
                'contacts',
                'contact_lists'
            ]
            
            for table in tables_to_check:
                try:
                    result = connection.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.fetchone()[0]
                    print(f"   {table:<25}: {count:>6} records")
                except Exception as e:
                    print(f"   {table:<25}: ERROR - {str(e)}")
            
            # Check for orphaned records
            print("\n🔍 Checking for orphaned records:")
            
            # 1. Check business_managers without valid user_id
            try:
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM business_managers bm
                    LEFT JOIN user_details ud ON bm.user_id = ud.id
                    WHERE ud.id IS NULL
                """))
                orphaned_bm = result.fetchone()[0]
                if orphaned_bm > 0:
                    print(f"   ⚠️  {orphaned_bm} business_managers with invalid user_id")
                else:
                    print(f"   ✅ business_managers: All have valid user_id")
            except Exception as e:
                print(f"   ❌ Error checking business_managers: {str(e)}")
            
            # 2. Check whatsapp_business_accounts without valid user_id
            try:
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM whatsapp_business_accounts wba
                    LEFT JOIN user_details ud ON wba.user_id = ud.id
                    WHERE ud.id IS NULL
                """))
                orphaned_wba = result.fetchone()[0]
                if orphaned_wba > 0:
                    print(f"   ⚠️  {orphaned_wba} whatsapp_business_accounts with invalid user_id")
                else:
                    print(f"   ✅ whatsapp_business_accounts: All have valid user_id")
            except Exception as e:
                print(f"   ❌ Error checking whatsapp_business_accounts: {str(e)}")
            
            # 3. Check phone_numbers without valid waba_id
            try:
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM phone_numbers pn
                    LEFT JOIN whatsapp_business_accounts wba ON pn.waba_id = wba.waba_id
                    WHERE wba.waba_id IS NULL
                """))
                orphaned_phones = result.fetchone()[0]
                if orphaned_phones > 0:
                    print(f"   ⚠️  {orphaned_phones} phone_numbers with invalid waba_id")
                else:
                    print(f"   ✅ phone_numbers: All have valid waba_id")
            except Exception as e:
                print(f"   ❌ Error checking phone_numbers: {str(e)}")
            
            # 4. Check flowchart_templates without valid user_id
            try:
                result = connection.execute(text("""
                    SELECT COUNT(*) FROM flowchart_templates ft
                    LEFT JOIN user_details ud ON ft.user_id = ud.id
                    WHERE ft.user_id IS NOT NULL AND ud.id IS NULL
                """))
                orphaned_flowcharts = result.fetchone()[0]
                if orphaned_flowcharts > 0:
                    print(f"   ⚠️  {orphaned_flowcharts} flowchart_templates with invalid user_id")
                else:
                    print(f"   ✅ flowchart_templates: All have valid user_id")
            except Exception as e:
                print(f"   ❌ Error checking flowchart_templates: {str(e)}")
            
            # Check for duplicate records
            print("\n🔍 Checking for duplicate records:")
            
            # Check for duplicate phone numbers
            try:
                result = connection.execute(text("""
                    SELECT display_phone_number, user_id, COUNT(*) as count
                    FROM phone_numbers 
                    WHERE display_phone_number IS NOT NULL 
                    AND user_id IS NOT NULL
                    GROUP BY display_phone_number, user_id
                    HAVING COUNT(*) > 1
                """))
                duplicates = result.fetchall()
                if duplicates:
                    print(f"   ⚠️  Found {len(duplicates)} duplicate phone number combinations:")
                    for dup in duplicates:
                        print(f"      - {dup[0]} (user: {dup[1]}) appears {dup[2]} times")
                else:
                    print(f"   ✅ phone_numbers: No duplicates found")
            except Exception as e:
                print(f"   ❌ Error checking phone duplicates: {str(e)}")
            
            # Show remaining users and their data
            print("\n👥 Current users and their data:")
            try:
                result = connection.execute(text("""
                    SELECT 
                        ud.id,
                        ud.email,
                        ud.first_name,
                        ud.last_name,
                        ud.status,
                        COUNT(DISTINCT wba.waba_id) as waba_count,
                        COUNT(DISTINCT pn.id) as phone_count,
                        COUNT(DISTINCT ft.id) as flowchart_count
                    FROM user_details ud
                    LEFT JOIN whatsapp_business_accounts wba ON ud.id = wba.user_id
                    LEFT JOIN phone_numbers pn ON ud.id = pn.user_id
                    LEFT JOIN flowchart_templates ft ON ud.id = ft.user_id
                    GROUP BY ud.id, ud.email, ud.first_name, ud.last_name, ud.status
                    ORDER BY ud.email
                """))
                
                users = result.fetchall()
                if users:
                    for user in users:
                        name = f"{user[2]} {user[3]}" if user[2] and user[3] else "No name"
                        print(f"   📧 {user[1]} ({name})")
                        print(f"      ID: {user[0]}")
                        print(f"      Status: {user[4]}")
                        print(f"      WABAs: {user[5]}, Phones: {user[6]}, Flowcharts: {user[7]}")
                        print()
                else:
                    print("   ❌ No users found in database!")
            except Exception as e:
                print(f"   ❌ Error checking users: {str(e)}")
            
            print("🎯 Verification completed!")
            return True
            
    except Exception as e:
        print(f"❌ Error during verification: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def cleanup_orphaned_data():
    """Clean up orphaned data found during verification"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found")
            return False
        
        engine = create_engine(database_url)
        
        print("\n🧹 Cleaning up orphaned data...")
        
        with engine.connect() as connection:
            trans = connection.begin()
            
            try:
                # Clean up orphaned business_managers
                result = connection.execute(text("""
                    DELETE FROM business_managers 
                    WHERE user_id NOT IN (SELECT id FROM user_details)
                """))
                deleted_bm = result.rowcount
                if deleted_bm > 0:
                    print(f"   🗑️  Deleted {deleted_bm} orphaned business_managers")
                
                # Clean up orphaned whatsapp_business_accounts
                result = connection.execute(text("""
                    DELETE FROM whatsapp_business_accounts 
                    WHERE user_id NOT IN (SELECT id FROM user_details)
                """))
                deleted_wba = result.rowcount
                if deleted_wba > 0:
                    print(f"   🗑️  Deleted {deleted_wba} orphaned whatsapp_business_accounts")
                
                # Clean up orphaned phone_numbers
                result = connection.execute(text("""
                    DELETE FROM phone_numbers 
                    WHERE waba_id NOT IN (SELECT waba_id FROM whatsapp_business_accounts)
                """))
                deleted_phones = result.rowcount
                if deleted_phones > 0:
                    print(f"   🗑️  Deleted {deleted_phones} orphaned phone_numbers")
                
                # Clean up orphaned flowchart_templates
                result = connection.execute(text("""
                    DELETE FROM flowchart_templates 
                    WHERE user_id IS NOT NULL 
                    AND user_id NOT IN (SELECT id FROM user_details)
                """))
                deleted_flowcharts = result.rowcount
                if deleted_flowcharts > 0:
                    print(f"   🗑️  Deleted {deleted_flowcharts} orphaned flowchart_templates")
                
                # Clean up orphaned chat_logs
                result = connection.execute(text("""
                    DELETE FROM chat_logs 
                    WHERE waba_id IS NOT NULL 
                    AND waba_id NOT IN (SELECT waba_id FROM whatsapp_business_accounts)
                """))
                deleted_chats = result.rowcount
                if deleted_chats > 0:
                    print(f"   🗑️  Deleted {deleted_chats} orphaned chat_logs")
                
                trans.commit()
                print(f"   ✅ Cleanup completed successfully!")
                
                total_deleted = deleted_bm + deleted_wba + deleted_phones + deleted_flowcharts + deleted_chats
                if total_deleted == 0:
                    print(f"   ℹ️  No orphaned data found to clean")
                
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"   ❌ Error during cleanup: {str(e)}")
                return False
                
    except Exception as e:
        print(f"❌ Cleanup error: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔍 Database Verification After Manual Deletions")
    print("=" * 50)
    
    # First verify the current state
    if verify_database_state():
        
        # Ask if user wants to clean up orphaned data
        print("\n" + "=" * 50)
        response = input("🧹 Do you want to clean up any orphaned data found? (y/N): ").strip().lower()
        
        if response in ['y', 'yes']:
            if cleanup_orphaned_data():
                print("\n🎉 Database cleanup completed!")
                print("💡 Your database should now be consistent.")
            else:
                print("\n❌ Cleanup failed")
        else:
            print("\n👍 Verification completed without cleanup")
    else:
        print("\n❌ Verification failed")
