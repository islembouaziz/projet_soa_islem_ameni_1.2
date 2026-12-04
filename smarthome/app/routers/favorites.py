"""
SmartHome — Favorites Router
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db, get_replica_db
from app.models.user import User
from app.models.property import Property
from app.models.favorite import Favorite
from app.schemas.favorite import FavoriteCreate, FavoriteResponse, FavoriteWithPropertyResponse
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/v1/favorites", tags=["Favorites"])


@router.post("", response_model=FavoriteResponse, status_code=status.HTTP_201_CREATED)
def add_favorite(
    payload: FavoriteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a property to the authenticated user's favorites."""
    prop = db.query(Property).filter(Property.id == payload.property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    existing = (
        db.query(Favorite)
        .filter(Favorite.user_id == current_user.id, Favorite.property_id == payload.property_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Property is already in favorites")

    fav = Favorite(user_id=current_user.id, property_id=payload.property_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return fav


@router.get("/my", response_model=List[FavoriteWithPropertyResponse])
def list_my_favorites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_replica_db),
):
    """List all favorite properties for the authenticated user."""
    favorites = (
        db.query(Favorite)
        .options(joinedload(Favorite.property).joinedload(Property.images))
        .filter(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
        .all()
    )

    result = []
    for fav in favorites:
        prop = fav.property
        primary_img = None
        if prop and prop.images:
            primary = next((img for img in prop.images if img.is_primary), prop.images[0])
            primary_img = primary.image_url

        result.append(FavoriteWithPropertyResponse(
            id=fav.id,
            property_id=fav.property_id,
            created_at=fav.created_at,
            property_title=prop.title if prop else None,
            property_location=prop.location if prop else None,
            property_price=prop.asking_price if prop else None,
            property_image=primary_img,
        ))
    return result


@router.delete("/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    property_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a property from the authenticated user's favorites."""
    fav = (
        db.query(Favorite)
        .filter(Favorite.user_id == current_user.id, Favorite.property_id == property_id)
        .first()
    )
    if not fav:
        raise HTTPException(status_code=404, detail="Favorite not found")

    db.delete(fav)
    db.commit()
    return None
