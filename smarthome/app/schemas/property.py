"""
SmartHome — Property Schemas (Pydantic)
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, model_validator


# ── Image Schemas ──
class PropertyImageCreate(BaseModel):
    image_url: str = Field(..., max_length=1000)
    caption: Optional[str] = None
    is_primary: bool = False
    order: int = 0


class PropertyImageResponse(BaseModel):
    id: int
    image_url: str
    caption: Optional[str] = None
    is_primary: bool
    order: int

    class Config:
        from_attributes = True


# ── Property Create ──
class PropertyCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=300)
    description: Optional[str] = None
    property_type: str = Field(..., pattern="^(APARTMENT|HOUSE|VILLA|STUDIO|PENTHOUSE)$")
    location: str = Field(..., max_length=255)
    address: Optional[str] = None
    surface: float = Field(..., gt=0)
    bedrooms: int = Field(..., ge=0)
    bathrooms: int = Field(..., ge=0)
    asking_price: float = Field(..., gt=0)

    # Optional ML features for prediction
    overall_qual: Optional[int] = Field(None, ge=1, le=10)
    year_built: Optional[int] = Field(None, ge=1800, le=2030)
    garage_cars: Optional[int] = Field(None, ge=0, le=5)
    lot_area: Optional[float] = Field(None, gt=0)
    has_central_air: Optional[bool] = True
    total_basement_sf: Optional[float] = Field(None, ge=0)

    # Images
    images: Optional[List[PropertyImageCreate]] = None


# ── Property Update ──
class PropertyUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=5, max_length=300)
    description: Optional[str] = None
    property_type: Optional[str] = Field(None, pattern="^(APARTMENT|HOUSE|VILLA|STUDIO|PENTHOUSE)$")
    location: Optional[str] = None
    address: Optional[str] = None
    surface: Optional[float] = Field(None, gt=0)
    bedrooms: Optional[int] = Field(None, ge=0)
    bathrooms: Optional[int] = Field(None, ge=0)
    asking_price: Optional[float] = Field(None, gt=0)
    status: Optional[str] = Field(None, pattern="^(AVAILABLE|PENDING|SOLD|WITHDRAWN)$")
    overall_qual: Optional[int] = Field(None, ge=1, le=10)
    year_built: Optional[int] = None
    garage_cars: Optional[int] = None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self):
        required_fields = {
            "title", "property_type", "location", "surface", "bedrooms",
            "bathrooms", "asking_price", "status",
        }
        for field_name in required_fields & self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


# ── Property Response ──
class PropertyResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    property_type: str
    location: str
    address: Optional[str] = None
    surface: float
    bedrooms: int
    bathrooms: int
    asking_price: float
    predicted_price: Optional[float] = None
    status: str
    is_demo: bool
    overall_qual: Optional[int] = None
    year_built: Optional[int] = None
    garage_cars: Optional[int] = None
    lot_area: Optional[float] = None
    has_central_air: Optional[bool] = None
    total_basement_sf: Optional[float] = None
    owner_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    images: List[PropertyImageResponse] = []

    class Config:
        from_attributes = True


# ── Property List (paginated) ──
class PropertyListResponse(BaseModel):
    items: List[PropertyResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ── Property Search/Filter ──
class PropertyFilter(BaseModel):
    property_type: Optional[str] = None
    location: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    min_surface: Optional[float] = None
    max_surface: Optional[float] = None
    min_bedrooms: Optional[int] = None
    max_bedrooms: Optional[int] = None
    status: Optional[str] = None
    search: Optional[str] = None  # Full-text search in title/description
