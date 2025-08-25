
#!/usr/bin/env python3
"""
Test script for analytics population function
"""

import os
import sys
from datetime import date, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_analytics_population():
    """Test the analytics population function"""
    try:
        from populate_analytics import populate_daily_analytics, populate_all_wabas_analytics
        
        print("🧪 Testing Analytics Population Function")
        print("=" * 50)
        
        # Test 1: Get a WABA ID from the database
        from sqlalchemy import create_engine, text
        from sqlalchemy.orm import sessionmaker
        
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found")
            return False
            
        engine = create_engine(database_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # Get first WABA
        waba_query = text("SELECT id FROM whatsapp_business_accounts LIMIT 1")
        result = session.execute(waba_query).fetchone()
        
        if not result:
            print("❌ No WABAs found in database")
            session.close()
            return False
            
        waba_id = result[0]
        session.close()
        
        print(f"📊 Testing with WABA ID: {waba_id}")
        
        # Test 2: Populate analytics for today
        print("\n🔄 Test 1: Populate analytics for today")
        result = populate_daily_analytics(waba_id)
        
        if result:
            print("✅ Successfully populated today's analytics")
            print(f"   Metrics: {result['metrics']}")
        else:
            print("❌ Failed to populate today's analytics")
            return False
        
        # Test 3: Populate analytics for yesterday
        print("\n🔄 Test 2: Populate analytics for yesterday")
        yesterday = date.today() - timedelta(days=1)
        result = populate_daily_analytics(waba_id, yesterday)
        
        if result:
            print("✅ Successfully populated yesterday's analytics")
            print(f"   Metrics: {result['metrics']}")
        else:
            print("❌ Failed to populate yesterday's analytics")
            return False
        
        # Test 4: Check if data was stored in database
        print("\n🔄 Test 3: Verify data in analytics_data table")
        engine = create_engine(database_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        check_query = text("""
            SELECT metric_name, metric_value, date 
            FROM analytics_data 
            WHERE waba_id = :waba_id 
            ORDER BY date DESC, metric_name
            LIMIT 10
        """)
        
        records = session.execute(check_query, {'waba_id': waba_id}).fetchall()
        session.close()
        
        if records:
            print("✅ Found analytics data in database:")
            for metric_name, metric_value, record_date in records:
                print(f"   {record_date}: {metric_name} = {metric_value}")
        else:
            print("❌ No analytics data found in database")
            return False
        
        print("\n🎉 All tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        return False


if __name__ == "__main__":
    success = test_analytics_population()
    sys.exit(0 if success else 1)
