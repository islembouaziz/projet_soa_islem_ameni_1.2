"""
SmartHome — Prediction Model
Stores ML prediction history and model versioning.
"""

from datetime import datetime

from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="CASCADE"), nullable=True, index=True)
    predicted_price = Column(Float, nullable=False)
    model_name = Column(String(100), nullable=False, default="RandomForest")
    model_version = Column(String(50), nullable=False, default="1.0.0")
    features_json = Column(Text, nullable=True)  # JSON snapshot of input features
    mae_estimate = Column(Float, nullable=True)   # Estimated MAE for this prediction
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    property = relationship("Property", back_populates="predictions")
