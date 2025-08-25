
#!/usr/bin/env python3
"""
Script to check user status by email address
"""

import os
import sys
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
load_dotenv()

def check_user_status(email):
    """Check the status of a user by email address"""
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return False

        engine = create_engine(database_url)
        
        print(f"🔍 Checking status for email: {email}")
        print("-" * 60)
        
        # Query user_details table
        query = """
        SELECT 
            id,
            email,
            first_name,
            last_name,
            phone_number,
            status,
            created_at
        FROM user_details 
        WHERE email = :email
        """
        
        with engine.connect() as connection:
            result = connection.execute(text(query), {"email": email})
            user = result.fetchone()
            
            if user:
                print("✅ User found!")
                print(f"User ID: {user[0]}")
                print(f"Email: {user[1]}")
                print(f"First Name: {user[2] or 'Not set'}")
                print(f"Last Name: {user[3] or 'Not set'}")
                print(f"Phone Number: {user[4] or 'Not set'}")
                print(f"Status: {user[5]}")
                print(f"Created At: {user[6]}")
                
                # Check for related data
                print("\n📊 Related Data:")
                print("-" * 30)
                
                # Check WhatsApp Business Accounts
                waba_query = """
                SELECT COUNT(*) FROM whatsapp_business_accounts 
                WHERE user_id = :user_id
                """
                waba_result = connection.execute(text(waba_query), {"user_id": str(user[0])})
                waba_count = waba_result.scalar()
                print(f"WhatsApp Business Accounts: {waba_count}")
                
                # Check Business Managers
                bm_query = """
                SELECT COUNT(*) FROM business_managers 
                WHERE user_id = :user_id
                """
                bm_result = connection.execute(text(bm_query), {"user_id": str(user[0])})
                bm_count = bm_result.scalar()
                print(f"Business Manager Accounts: {bm_count}")
                
                # Check Templates
                template_query = """
                SELECT COUNT(*) FROM whatsapp_templates 
                WHERE user_id = :user_id
                """
                template_result = connection.execute(text(template_query), {"user_id": str(user[0])})
                template_count = template_result.scalar()
                print(f"WhatsApp Templates: {template_count}")
                
                # Check Contact Lists
                contact_list_query = """
                SELECT COUNT(*) FROM contact_lists 
                WHERE user_id = :user_id
                """
                contact_list_result = connection.execute(text(contact_list_query), {"user_id": user[0]})
                contact_list_count = contact_list_result.scalar()
                print(f"Contact Lists: {contact_list_count}")
                
                # Check Contacts
                contact_query = """
                SELECT COUNT(*) FROM contacts 
                WHERE user_id = :user_id
                """
                contact_result = connection.execute(text(contact_query), {"user_id": user[0]})
                contact_count = contact_result.scalar()
                print(f"Contacts: {contact_count}")
                
                # Check Flowcharts
                flowchart_query = """
                SELECT COUNT(*) FROM flowchart_templates 
                WHERE user_id = :user_id
                """
                flowchart_result = connection.execute(text(flowchart_query), {"user_id": str(user[0])})
                flowchart_count = flowchart_result.scalar()
                print(f"Flowchart Templates: {flowchart_count}")
                
                return True
            else:
                print("❌ User not found!")
                
                # Check if email exists in old users table
                old_user_query = """
                SELECT id, email, created_at FROM users 
                WHERE email = :email
                """
                old_result = connection.execute(text(old_user_query), {"email": email})
                old_user = old_result.fetchone()
                
                if old_user:
                    print(f"⚠️  Found in old 'users' table:")
                    print(f"   ID: {old_user[0]}")
                    print(f"   Email: {old_user[1]}")
                    print(f"   Created At: {old_user[2]}")
                    print("   This user may need to be migrated to the new user_details table.")
                
                return False
        
    except Exception as e:
        print(f"❌ Error checking user status: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    email = "sahil.pate.30@gmail.com"
    if len(sys.argv) > 1:
        email = sys.argv[1]
    
    success = check_user_status(email)
    if success:
        print("\n✅ User status check completed!")
    else:
        print("\n❌ User status check failed!")
