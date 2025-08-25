
#!/usr/bin/env python3
"""
Script to add dummy chat data to the chat_logs table for testing
"""

import os
import sys
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

def add_dummy_chat_data():
    """Add dummy chat conversations to the chat_logs table"""
    try:
        # Get database URL
        database_url = os.environ.get('DATABASE_URL', 'sqlite:///app.db')
        engine = create_engine(database_url)
        
        print("🔄 Adding dummy chat data to chat_logs table...")
        print(f"📊 Database URL: {database_url.split('@')[1] if '@' in database_url else 'local'}")
        
        # Create session
        Session = sessionmaker(bind=engine)
        session = Session()
        
        # Sample phone numbers and conversations
        conversations = [
            {
                'from_number': '919876543210',
                'to_number': '918238457781',
                'messages': [
                    {'role': 'user', 'message': 'Hello! I need help with my order', 'minutes_ago': 30},
                    {'role': 'bot', 'message': 'Hi there! I\'d be happy to help you with your order. Can you please provide your order number?', 'minutes_ago': 29},
                    {'role': 'user', 'message': 'My order number is ORD123456', 'minutes_ago': 28},
                    {'role': 'bot', 'message': 'Thank you! I found your order ORD123456. It\'s currently being prepared and will be ready for pickup in 15 minutes.', 'minutes_ago': 27},
                    {'role': 'user', 'message': 'Great! Can I change the pickup time?', 'minutes_ago': 26},
                    {'role': 'bot', 'message': 'Absolutely! What time would work better for you?', 'minutes_ago': 25}
                ]
            },
            {
                'from_number': '919123456789',
                'to_number': '918238457781',
                'messages': [
                    {'role': 'user', 'message': 'Hi, I want to place a new order', 'minutes_ago': 45},
                    {'role': 'bot', 'message': 'Welcome! I\'d be happy to help you place an order. What would you like to order today?', 'minutes_ago': 44},
                    {'role': 'user', 'message': 'I want 2 pizzas and 1 pasta', 'minutes_ago': 43},
                    {'role': 'bot', 'message': 'Great choice! Which pizza flavors would you like? We have Margherita, Pepperoni, BBQ Chicken, and Veggie Supreme.', 'minutes_ago': 42}
                ]
            },
            {
                'from_number': '919999888777',
                'to_number': '918238457781',
                'messages': [
                    {'role': 'user', 'message': 'What are your business hours?', 'minutes_ago': 60},
                    {'role': 'bot', 'message': 'Our business hours are Monday to Sunday, 10:00 AM to 11:00 PM. We\'re currently open and ready to serve you!', 'minutes_ago': 59},
                    {'role': 'user', 'message': 'Do you deliver to Sector 15?', 'minutes_ago': 58},
                    {'role': 'bot', 'message': 'Yes, we do deliver to Sector 15! Delivery typically takes 30-45 minutes depending on traffic.', 'minutes_ago': 57}
                ]
            },
            {
                'from_number': '919555666777',
                'to_number': '918238457781',
                'messages': [
                    {'role': 'user', 'message': 'I have a complaint about my last order', 'minutes_ago': 120},
                    {'role': 'bot', 'message': 'I\'m sorry to hear that you had an issue with your order. I\'m here to help resolve this. Can you please tell me what happened?', 'minutes_ago': 119},
                    {'role': 'user', 'message': 'The food was cold when it arrived', 'minutes_ago': 118},
                    {'role': 'bot', 'message': 'I sincerely apologize for that experience. Cold food is definitely not acceptable. Let me arrange a full refund and a replacement order for you.', 'minutes_ago': 117}
                ]
            },
            {
                'from_number': '919777888999',
                'to_number': '918238457781',
                'messages': [
                    {'role': 'user', 'message': 'Can I book a table for tonight?', 'minutes_ago': 15},
                    {'role': 'bot', 'message': 'Of course! I can help you book a table. How many people will be joining you tonight?', 'minutes_ago': 14},
                    {'role': 'user', 'message': 'Table for 4 people at 8 PM', 'minutes_ago': 13},
                    {'role': 'bot', 'message': 'Perfect! I have a table for 4 available at 8:00 PM tonight. Can I get your name for the reservation?', 'minutes_ago': 12},
                    {'role': 'user', 'message': 'John Smith', 'minutes_ago': 11},
                    {'role': 'bot', 'message': 'Excellent! Your table for 4 is reserved for tonight at 8:00 PM under the name John Smith. We look forward to seeing you!', 'minutes_ago': 10}
                ]
            }
        ]
        
        # Get WABA ID for consistency
        waba_id = '733982826276092'  # Using the WABA ID from your config
        
        total_messages = 0
        
        for conversation in conversations:
            from_number = conversation['from_number']
            to_number = conversation['to_number']
            
            print(f"📞 Adding conversation from {from_number}")
            
            for msg in conversation['messages']:
                # Calculate timestamp
                timestamp = datetime.utcnow() - timedelta(minutes=msg['minutes_ago'])
                
                # Insert message
                insert_sql = text("""
                    INSERT INTO chat_logs (from_number, to_number, message, message_type, role, waba_id, timestamp, webhook_id)
                    VALUES (:from_number, :to_number, :message, :message_type, :role, :waba_id, :timestamp, :webhook_id)
                """)
                
                session.execute(insert_sql, {
                    'from_number': from_number if msg['role'] == 'user' else to_number,
                    'to_number': to_number if msg['role'] == 'user' else from_number,
                    'message': msg['message'],
                    'message_type': 'text',
                    'role': msg['role'],
                    'waba_id': waba_id,
                    'timestamp': timestamp,
                    'webhook_id': f"dummy_{from_number}_{msg['minutes_ago']}"
                })
                
                total_messages += 1
        
        # Commit all changes
        session.commit()
        session.close()
        
        print(f"✅ Successfully added {total_messages} dummy messages from {len(conversations)} conversations")
        
        # Verify the data
        print("\n🔍 Verifying chat_logs table data...")
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT COUNT(*) as total_messages,
                       COUNT(DISTINCT from_number) as unique_senders
                FROM chat_logs
            """))
            
            row = result.fetchone()
            print(f"✅ Total messages in database: {row[0]}")
            print(f"✅ Unique phone numbers: {row[1]}")
            
            # Show recent conversations
            result = connection.execute(text("""
                SELECT from_number, message, role, timestamp
                FROM chat_logs
                WHERE role = 'user'
                ORDER BY timestamp DESC
                LIMIT 5
            """))
            
            print(f"\n📋 Recent user messages:")
            for row in result.fetchall():
                print(f"   📞 {row[0]}: {row[1][:50]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error adding dummy chat data: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_dummy_chat_data()
    if success:
        print("\n🎉 Dummy chat data added successfully!")
        print("💡 You can now visit /chat-history to see the conversations")
    else:
        print("\n❌ Failed to add dummy chat data")
        sys.exit(1)
