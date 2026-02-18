"""SQLAlchemy models for database persistence."""
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String

from app.db.database import Base


class AnalysisHistory(Base):
    """Historical record of analysis results."""

    __tablename__ = "analysis_history"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True, nullable=False)
    overall_score = Column(Float, nullable=False)
    recommendation = Column(String, nullable=False)
    trend = Column(String, nullable=False)
    reasoning = Column(String, nullable=True)
    dimensions_data = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<AnalysisHistory(ticker={self.ticker}, score={self.overall_score}, recommendation={self.recommendation})>"
