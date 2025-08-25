"""
Analytics Services
Business logic for analytics and dashboard data
"""
from flask import current_app
from app.whatsapp.models import ChatLog
from app.flowcharts.models import FlowchartTemplate
from app.analytics.models import AnalyticsData

def get_dashboard_data(user_email):
    """Get dashboard data for user"""
    try:
        # Get basic stats
        total_messages = ChatLog.query.count()
        total_flowcharts = FlowchartTemplate.query.filter_by(user_email=user_email).count()
        
        # Get recent chat logs
        recent_chats = ChatLog.query.order_by(ChatLog.timestamp.desc()).limit(10).all()
        
        # Get user's flowcharts
        user_flowcharts = FlowchartTemplate.query.filter_by(
            user_email=user_email
        ).order_by(FlowchartTemplate.updated_at.desc()).limit(5).all()
        
        return {
            'total_messages': total_messages,
            'total_flowcharts': total_flowcharts,
            'recent_chats': recent_chats,
            'user_flowcharts': user_flowcharts
        }
        
    except Exception as e:
        current_app.logger.error(f"❌ Dashboard data error: {str(e)}")
        return {
            'total_messages': 0,
            'total_flowcharts': 0,
            'recent_chats': [],
            'user_flowcharts': []
        }