"""
SmartHome — Property Model
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Enum, Boolean, Text, ForeignKey
)
from sqlalchemy.orm import relationship

from app.database import Base


class PropertyType(str, enum.Enum):
    APARTMENT = "APARTMENT"
    HOUSE = "HOUSE"
    VILLA = "VILLA"
    STUDIO = "STUDIO"
    PENTHOUSE = "PENTHOUSE"


class PropertyStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    PENDING = "PENDING"
    SOLD = "SOLD"
    WITHDRAWN = "WITHDRAWN"


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=True)
    property_type = Column(Enum(PropertyType), nullable=False)
    location = Column(String(255), nullable=False)
    address = Column(String(500), nullable=True)
    surface = Column(Float, nullable=False)  # in sq ft
    bedrooms = Column(Integer, nullable=False, default=1)
    bathrooms = Column(Integer, nullable=False, default=1)
    asking_price = Column(Float, nullable=False)
    predicted_price = Column(Float, nullable=True)
    status = Column(Enum(PropertyStatus), default=PropertyStatus.AVAILABLE, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)

    # ML-related features (stored for prediction reproducibility)
    overall_qual = Column(Integer, nullable=True)
    year_built = Column(Integer, nullable=True)
    garage_cars = Column(Integer, nullable=True, default=0)
    lot_area = Column(Float, nullable=True)
    has_central_air = Column(Boolean, nullable=True, default=True)
    total_basement_sf = Column(Float, nullable=True, default=0)

    # Foreign keys
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="properties")
    images = relationship("PropertyImage", back_populates="property", cascade="all, delete-orphan",
                          order_by="PropertyImage.order")
    predictions = relationship("Prediction", back_populates="property", cascade="all, delete-orphan")
    favorites = relationship("Favorite", back_populates="property", cascade="all, delete-orphan")
    enquiries = relationship("Enquiry", back_populates="property", cascade="all, delete-orphan")
