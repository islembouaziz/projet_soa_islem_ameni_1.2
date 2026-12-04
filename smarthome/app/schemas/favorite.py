"""
SmartHome — Favorite Schemas (Pydantic)
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class FavoriteCreate(BaseModel):
    property_id: int


class FavoriteResponse(BaseModel):
    id: int
    user_id: int
    property_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class FavoriteWithPropertyResponse(BaseModel):
    id: int
    property_id: int
    created_at: datetime
    # Inline property summary
    property_title: Optional[str] = None
    property_location: Optional[str] = None
    property_price: Optional[float] = None
    property_image: Optional[str] = None
