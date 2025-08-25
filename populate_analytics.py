
#!/usr/bin/env python3
"""
Daily Analytics Population Function
Calculates and stores daily metrics in the analytics_data table
"""

import os
import sys
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, text, func
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def populate_daily_analytics(waba_id, target_date=None):
    """
    Calculate and populate daily analytics for a specific WABA
    
    Args:
        waba_id (str): WhatsApp Business Account ID
        target_date (date, optional): Date to calculate metrics for. Defaults to today.
    
    Returns:
        dict: Summary of metrics calculated and stored
    """
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found in environment variables")
            return None
            
        # Use today if no date specified
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
            
        print(f"📊 Calculating analytics for WABA {waba_id} on {target_date}")
        
        # Create database connection
        engine = create_engine(database_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # Calculate date range for the target date
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = datetime.combine(target_date, datetime.max.time())
        
        metrics_calculated = {}
        
        # 1. Count messages_sent (assistant/bot messages)
        messages_sent_query = text("""
            SELECT COUNT(*) as count
            FROM chat_logs 
            WHERE waba_id = :waba_id 
            AND role = 'bot'
            AND timestamp >= :start_date 
            AND timestamp <= :end_date
        """)
        
        result = session.execute(messages_sent_query, {
            'waba_id': waba_id,
            'start_date': start_datetime,
            'end_date': end_datetime
        }).fetchone()
        
        messages_sent = result[0] if result else 0
        metrics_calculated['messages_sent'] = messages_sent
        
        # 2. Count user_messages
        user_messages_query = text("""
            SELECT COUNT(*) as count
            FROM chat_logs 
            WHERE waba_id = :waba_id 
            AND role = 'user'
            AND timestamp >= :start_date 
            AND timestamp <= :end_date
        """)
        
        result = session.execute(user_messages_query, {
            'waba_id': waba_id,
            'start_date': start_datetime,
            'end_date': end_datetime
        }).fetchone()
        
        user_messages = result[0] if result else 0
        metrics_calculated['user_messages'] = user_messages
        
        # 3. Calculate average response time
        avg_response_time = calculate_avg_response_time(session, waba_id, start_datetime, end_datetime)
        metrics_calculated['avg_response_time'] = avg_response_time
        
        # 4. Count new users (unique phone numbers in user_sessions starting today)
        new_users_query = text("""
            SELECT COUNT(DISTINCT phone_number) as count
            FROM user_sessions 
            WHERE waba_id = :waba_id 
            AND DATE(session_start) = :target_date
        """)
        
        result = session.execute(new_users_query, {
            'waba_id': waba_id,
            'target_date': target_date
        }).fetchone()
        
        new_users = result[0] if result else 0
        metrics_calculated['new_users'] = new_users
        
        # 5. Store metrics in analytics_data table (upsert logic)
        metrics_to_store = {
            'messages_sent': messages_sent,
            'user_messages': user_messages,
            'avg_response_time': avg_response_time,
            'new_users': new_users
        }
        
        stored_count = 0
        for metric_name, metric_value in metrics_to_store.items():
            # Check if record exists
            existing_query = text("""
                SELECT id FROM analytics_data 
                WHERE waba_id = :waba_id 
                AND metric_name = :metric_name 
                AND date = :target_date
            """)
            
            existing = session.execute(existing_query, {
                'waba_id': waba_id,
                'metric_name': metric_name,
                'target_date': target_date
            }).fetchone()
            
            if existing:
                # Update existing record
                update_query = text("""
                    UPDATE analytics_data 
                    SET metric_value = :metric_value, created_at = CURRENT_TIMESTAMP
                    WHERE waba_id = :waba_id 
                    AND metric_name = :metric_name 
                    AND date = :target_date
                """)
                
                session.execute(update_query, {
                    'waba_id': waba_id,
                    'metric_name': metric_name,
                    'metric_value': metric_value,
                    'target_date': target_date
                })
                print(f"   ✅ Updated {metric_name}: {metric_value}")
            else:
                # Insert new record
                insert_query = text("""
                    INSERT INTO analytics_data (waba_id, metric_name, metric_value, date, created_at)
                    VALUES (:waba_id, :metric_name, :metric_value, :target_date, CURRENT_TIMESTAMP)
                """)
                
                session.execute(insert_query, {
                    'waba_id': waba_id,
                    'metric_name': metric_name,
                    'metric_value': metric_value,
                    'target_date': target_date
                })
                print(f"   ✅ Inserted {metric_name}: {metric_value}")
            
            stored_count += 1
        
        # Commit all changes
        session.commit()
        session.close()
        
        print(f"🎉 Successfully stored {stored_count} metrics for WABA {waba_id} on {target_date}")
        
        return {
            'waba_id': waba_id,
            'date': target_date.isoformat(),
            'metrics': metrics_calculated,
            'stored_count': stored_count
        }
        
    except Exception as e:
        print(f"❌ Error calculating analytics for WABA {waba_id}: {str(e)}")
        if 'session' in locals():
            session.rollback()
            session.close()
        return None


def calculate_avg_response_time(session, waba_id, start_datetime, end_datetime):
    """
    Calculate average response time between user messages and bot responses
    
    Args:
        session: Database session
        waba_id (str): WhatsApp Business Account ID
        start_datetime (datetime): Start of date range
        end_datetime (datetime): End of date range
    
    Returns:
        int: Average response time in seconds
    """
    try:
        # Get all chat messages for the day, ordered by timestamp
        messages_query = text("""
            SELECT role, timestamp, from_number
            FROM chat_logs 
            WHERE waba_id = :waba_id 
            AND timestamp >= :start_date 
            AND timestamp <= :end_date
            ORDER BY from_number, timestamp
        """)
        
        messages = session.execute(messages_query, {
            'waba_id': waba_id,
            'start_date': start_datetime,
            'end_date': end_datetime
        }).fetchall()
        
        if not messages:
            return 0
        
        response_times = []
        
        # Group messages by phone number
        conversations = {}
        for role, timestamp, from_number in messages:
            if from_number not in conversations:
                conversations[from_number] = []
            conversations[from_number].append((role, timestamp))
        
        # Calculate response times for each conversation
        for phone_number, msgs in conversations.items():
            for i in range(len(msgs) - 1):
                current_role, current_time = msgs[i]
                next_role, next_time = msgs[i + 1]
                
                # If user message followed by bot message, calculate response time
                if current_role == 'user' and next_role == 'bot':
                    response_time = (next_time - current_time).total_seconds()
                    if response_time > 0 and response_time < 3600:  # Max 1 hour response time
                        response_times.append(response_time)
        
        # Calculate average
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            return int(avg_response_time)
        else:
            return 0
            
    except Exception as e:
        print(f"⚠️ Error calculating response time: {str(e)}")
        return 0


def populate_all_wabas_analytics(target_date=None):
    """
    Populate analytics for all WABAs in the system
    
    Args:
        target_date (date, optional): Date to calculate metrics for. Defaults to today.
    
    Returns:
        list: Summary of results for each WABA
    """
    try:
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found")
            return []
            
        engine = create_engine(database_url)
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # Get all WABA IDs
        wabas_query = text("SELECT DISTINCT id FROM whatsapp_business_accounts")
        wabas = session.execute(wabas_query).fetchall()
        session.close()
        
        if not wabas:
            print("⚠️ No WABAs found in the system")
            return []
        
        results = []
        for (waba_id,) in wabas:
            print(f"\n📊 Processing WABA: {waba_id}")
            result = populate_daily_analytics(waba_id, target_date)
            if result:
                results.append(result)
        
        return results
        
    except Exception as e:
        print(f"❌ Error in populate_all_wabas_analytics: {str(e)}")
        return []


if __name__ == "__main__":
    """
    Command line usage:
    python populate_analytics.py                    # All WABAs, today
    python populate_analytics.py WABA_ID           # Specific WABA, today  
    python populate_analytics.py WABA_ID 2025-01-15 # Specific WABA, specific date
    python populate_analytics.py all 2025-01-15    # All WABAs, specific date
    """
    
    if len(sys.argv) == 1:
        # No arguments - populate all WABAs for today
        print("🚀 Populating analytics for all WABAs (today)")
        results = populate_all_wabas_analytics()
        print(f"\n📊 Processed {len(results)} WABAs")
        
    elif len(sys.argv) == 2:
        waba_id = sys.argv[1]
        if waba_id.lower() == 'all':
            # All WABAs for today
            print("🚀 Populating analytics for all WABAs (today)")
            results = populate_all_wabas_analytics()
            print(f"\n📊 Processed {len(results)} WABAs")
        else:
            # Specific WABA for today
            print(f"🚀 Populating analytics for WABA {waba_id} (today)")
            result = populate_daily_analytics(waba_id)
            if result:
                print(f"✅ Successfully processed WABA {waba_id}")
            else:
                print(f"❌ Failed to process WABA {waba_id}")
                
    elif len(sys.argv) == 3:
        waba_id = sys.argv[1]
        target_date_str = sys.argv[2]
        
        try:
            target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
        except ValueError:
            print("❌ Invalid date format. Use YYYY-MM-DD")
            sys.exit(1)
        
        if waba_id.lower() == 'all':
            # All WABAs for specific date
            print(f"🚀 Populating analytics for all WABAs ({target_date})")
            results = populate_all_wabas_analytics(target_date)
            print(f"\n📊 Processed {len(results)} WABAs")
        else:
            # Specific WABA for specific date
            print(f"🚀 Populating analytics for WABA {waba_id} ({target_date})")
            result = populate_daily_analytics(waba_id, target_date)
            if result:
                print(f"✅ Successfully processed WABA {waba_id}")
            else:
                print(f"❌ Failed to process WABA {waba_id}")
    else:
        print("Usage:")
        print("  python populate_analytics.py                    # All WABAs, today")
        print("  python populate_analytics.py WABA_ID           # Specific WABA, today")
        print("  python populate_analytics.py WABA_ID 2025-01-15 # Specific WABA, specific date")
        print("  python populate_analytics.py all 2025-01-15    # All WABAs, specific date")
        sys.exit(1)
