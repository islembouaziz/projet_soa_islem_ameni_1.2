"""
SmartHome — Properties Router
Full CRUD, catalogue listing, search, filtering, and property images.
Read endpoints use the replica session when configured.
"""

import math
import uuid
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_

from app.database import get_db, get_replica_db
from app.models.user import User, UserRole
from app.models.property import Property, PropertyType, PropertyStatus
from app.models.property_image import PropertyImage
from app.schemas.property import (
    PropertyCreate,
    PropertyUpdate,
    PropertyResponse,
    PropertyListResponse,
    PropertyImageCreate,
    PropertyImageResponse,
)
from app.services.auth import get_current_user, require_role
from app.ml.predictor import predictor
from app.config import settings

router = APIRouter(prefix="/api/v1/properties", tags=["Properties"])
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
IMAGE_SIGNATURES = {
    "image/jpeg": lambda content: content.startswith(b"\xff\xd8\xff"),
    "image/png": lambda content: content.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/gif": lambda content: content.startswith((b"GIF87a", b"GIF89a")),
    "image/webp": lambda content: len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP",
}


@router.get("", response_model=PropertyListResponse)
def list_properties(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    property_type: Optional[str] = None,
    location: Optional[str] = None,
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    min_surface: Optional[float] = Query(None, ge=0),
    max_surface: Optional[float] = Query(None, ge=0),
    min_bedrooms: Optional[int] = Query(None, ge=0),
    max_bedrooms: Optional[int] = Query(None, ge=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    is_demo: Optional[bool] = None,
    sort_by: str = Query("created_at", pattern="^(created_at|asking_price|surface|bedrooms)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_replica_db),
):
    """Browse and filter the property catalogue (reads from replica if available)."""
    query = db.query(Property).options(joinedload(Property.images))

    if property_type:
        try:
            query = query.filter(Property.property_type == PropertyType(property_type.upper()))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid property_type: {property_type}")

    if location:
        query = query.filter(Property.location.ilike(f"%{location}%"))
    if min_price is not None:
        query = query.filter(Property.asking_price >= min_price)
    if max_price is not None:
        query = query.filter(Property.asking_price <= max_price)
    if min_surface is not None:
        query = query.filter(Property.surface >= min_surface)
    if max_surface is not None:
        query = query.filter(Property.surface <= max_surface)
    if min_bedrooms is not None:
        query = query.filter(Property.bedrooms >= min_bedrooms)
    if max_bedrooms is not None:
        query = query.filter(Property.bedrooms <= max_bedrooms)
    if status_filter:
        try:
            query = query.filter(Property.status == PropertyStatus(status_filter.upper()))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status_filter}")
    if is_demo is not None:
        query = query.filter(Property.is_demo == is_demo)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Property.title.ilike(pattern),
                Property.description.ilike(pattern),
                Property.location.ilike(pattern),
            )
        )

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))

    sort_col = getattr(Property, sort_by, Property.created_at)
    query = query.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return PropertyListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{property_id}", response_model=PropertyResponse)
def get_property(property_id: int, db: Session = Depends(get_replica_db)):
    """Get a single property by ID (reads from replica if available)."""
    prop = (
        db.query(Property)
        .options(joinedload(Property.images))
        .filter(Property.id == property_id)
        .first()
    )
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop


@router.post("", response_model=PropertyResponse, status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreate,
    current_user: User = Depends(require_role(UserRole.SELLER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Create a new property listing (SELLER or ADMIN only)."""
    predicted_price = None
    if predictor.is_loaded:
        try:
            ml_features = {
                "OverallQual": payload.overall_qual or 6,
                "GrLivArea": int(payload.surface),
                "TotalBsmtSF": int(payload.total_basement_sf or 0),
                "YearBuilt": payload.year_built or 2005,
                "YrSold": 2010,
                "GarageCars": payload.garage_cars or 1,
                "FullBath": payload.bathrooms,
                "TotRmsAbvGrd": max(3, payload.bedrooms + 2),
                "LotArea": int(payload.lot_area or 7500),
                "Neighborhood": payload.location,
                "CentralAir": "Y" if payload.has_central_air else "N",
            }
            predicted_price, _ = predictor.predict(ml_features)
        except Exception:
            predicted_price = None

    prop = Property(
        title=payload.title,
        description=payload.description,
        property_type=PropertyType(payload.property_type),
        location=payload.location,
        address=payload.address,
        surface=payload.surface,
        bedrooms=payload.bedrooms,
        bathrooms=payload.bathrooms,
        asking_price=payload.asking_price,
        predicted_price=predicted_price,
        status=PropertyStatus.AVAILABLE,
        is_demo=False,
        overall_qual=payload.overall_qual,
        year_built=payload.year_built,
        garage_cars=payload.garage_cars,
        lot_area=payload.lot_area,
        has_central_air=payload.has_central_air,
        total_basement_sf=payload.total_basement_sf,
        owner_id=current_user.id,
    )
    db.add(prop)
    db.flush()

    if payload.images:
        primary_assigned = False
        for idx, img in enumerate(payload.images):
            make_primary = (img.is_primary and not primary_assigned) or (idx == 0 and not primary_assigned)
            db.add(PropertyImage(
                property_id=prop.id,
                image_url=img.image_url,
                caption=img.caption,
                is_primary=make_primary,
                order=img.order or idx,
            ))
            primary_assigned = primary_assigned or make_primary

    db.commit()
    db.refresh(prop)
    return prop


@router.put("/{property_id}", response_model=PropertyResponse)
def update_property(
    property_id: int,
    payload: PropertyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a property listing (owner or ADMIN only)."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    if prop.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to update this property")

    update_data = payload.model_dump(exclude_unset=True)
    if "property_type" in update_data:
        update_data["property_type"] = PropertyType(update_data["property_type"])
    if "status" in update_data:
        update_data["status"] = PropertyStatus(update_data["status"])

    for key, value in update_data.items():
        setattr(prop, key, value)

    db.commit()
    db.refresh(prop)
    return prop


@router.delete("/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_property(
    property_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a property listing (owner or ADMIN only)."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    if prop.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to delete this property")

    db.delete(prop)
    db.commit()
    return None


@router.post("/{property_id}/images", response_model=PropertyImageResponse, status_code=status.HTTP_201_CREATED)
def add_property_image(
    property_id: int,
    payload: PropertyImageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add an image to an existing property (owner or ADMIN only)."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    if prop.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to modify this property")

    if payload.is_primary:
        db.query(PropertyImage).filter(
            PropertyImage.property_id == property_id,
            PropertyImage.is_primary.is_(True),
        ).update({PropertyImage.is_primary: False}, synchronize_session=False)

    img = PropertyImage(
        property_id=property_id,
        image_url=payload.image_url,
        caption=payload.caption,
        is_primary=payload.is_primary,
        order=payload.order,
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return img


@router.post(
    "/{property_id}/images/upload",
    response_model=PropertyImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_property_image(
    property_id: int,
    file: UploadFile = File(...),
    caption: Optional[str] = Query(None, max_length=255),
    is_primary: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a bounded JPEG, PNG, WebP, or GIF image for an owned listing."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    if prop.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to modify this property")

    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG, WebP, or GIF image")

    content = await file.read(settings.MAX_IMAGE_SIZE_BYTES + 1)
    if len(content) > settings.MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the configured size limit")
    if not IMAGE_SIGNATURES[content_type](content):
        raise HTTPException(status_code=415, detail="Image content does not match its media type")

    extension = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}[content_type]
    filename = f"{uuid.uuid4().hex}{extension}"
    image_path = Path(settings.UPLOAD_DIR) / filename
    image_path.write_bytes(content)
    try:
        if is_primary:
            db.query(PropertyImage).filter(
                PropertyImage.property_id == property_id,
                PropertyImage.is_primary.is_(True),
            ).update({PropertyImage.is_primary: False}, synchronize_session=False)

        image = PropertyImage(
            property_id=property_id,
            image_url=f"/uploads/{filename}",
            caption=caption,
            is_primary=is_primary or not prop.images,
            order=len(prop.images),
        )
        db.add(image)
        db.commit()
        db.refresh(image)
        return image
    except Exception:
        db.rollback()
        image_path.unlink(missing_ok=True)
        raise


@router.get("/{property_id}/images", response_model=List[PropertyImageResponse])
def list_property_images(property_id: int, db: Session = Depends(get_replica_db)):
    """List all images for a property."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop.images
