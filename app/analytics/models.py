"""
Analytics Models
Database models for analytics and reporting data
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Date, DateTime
from app.extensions import db

class AnalyticsData(db.Model):
    """Analytics data storage"""
    __tablename__ = 'analytics_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    waba_id = Column(String(100), nullable=False)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Integer, nullable=False)
    date = Column(Date, nullable=False, default=datetime.utcnow().date)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<AnalyticsData {self.metric_name}: {self.metric_value} on {self.date}>'