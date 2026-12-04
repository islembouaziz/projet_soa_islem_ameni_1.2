"""
SmartHome — Enquiry Schemas (Pydantic)
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class EnquiryCreate(BaseModel):
    property_id: int
    subject: Optional[str] = Field(None, max_length=300)
    message: str = Field(..., min_length=10, max_length=5000)


class EnquiryResponse(BaseModel):
    id: int
    sender_id: int
    property_id: int
    subject: Optional[str] = None
    message: str
    is_read: bool
    created_at: datetime
    # Enriched fields
    sender_name: Optional[str] = None
    property_title: Optional[str] = None

    class Config:
        from_attributes = True


class EnquiryMarkRead(BaseModel):
    is_read: bool = True
