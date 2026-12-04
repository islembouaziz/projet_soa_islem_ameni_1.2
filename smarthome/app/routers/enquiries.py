"""
SmartHome — Enquiries Router
Messages sent by buyers to property sellers.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db, get_replica_db
from app.models.user import User, UserRole
from app.models.property import Property
from app.models.enquiry import Enquiry
from app.schemas.enquiry import EnquiryCreate, EnquiryResponse, EnquiryMarkRead
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/v1/enquiries", tags=["Enquiries"])


def _to_response(enq: Enquiry) -> EnquiryResponse:
    return EnquiryResponse(
        id=enq.id,
        sender_id=enq.sender_id,
        property_id=enq.property_id,
        subject=enq.subject,
        message=enq.message,
        is_read=enq.is_read,
        created_at=enq.created_at,
        sender_name=enq.sender.full_name or enq.sender.username if enq.sender else None,
        property_title=enq.property.title if enq.property else None,
    )


@router.post("", response_model=EnquiryResponse, status_code=status.HTTP_201_CREATED)
def send_enquiry(
    payload: EnquiryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send an enquiry message about a property to its seller."""
    prop = db.query(Property).filter(Property.id == payload.property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")

    enq = Enquiry(
        sender_id=current_user.id,
        property_id=payload.property_id,
        subject=payload.subject or f"Enquiry about {prop.title}",
        message=payload.message,
        is_read=False,
    )
    db.add(enq)
    db.commit()
    db.refresh(enq)
    return _to_response(enq)


@router.get("/sent", response_model=List[EnquiryResponse])
def list_sent_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_replica_db),
):
    """List all enquiries sent by the current user."""
    enquiries = (
        db.query(Enquiry)
        .options(joinedload(Enquiry.sender), joinedload(Enquiry.property))
        .filter(Enquiry.sender_id == current_user.id)
        .order_by(Enquiry.created_at.desc())
        .all()
    )
    return [_to_response(e) for e in enquiries]


@router.get("/received", response_model=List[EnquiryResponse])
def list_received_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_replica_db),
):
    """List all enquiries received for properties owned by the current user (or all for ADMIN)."""
    query = (
        db.query(Enquiry)
        .join(Property, Enquiry.property_id == Property.id)
        .options(joinedload(Enquiry.sender), joinedload(Enquiry.property))
    )
    if current_user.role != UserRole.ADMIN:
        query = query.filter(Property.owner_id == current_user.id)

    enquiries = query.order_by(Enquiry.created_at.desc()).all()
    return [_to_response(e) for e in enquiries]


@router.patch("/{enquiry_id}/read", response_model=EnquiryResponse)
def mark_enquiry_read(
    enquiry_id: int,
    payload: EnquiryMarkRead,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark an enquiry as read/unread (property owner or ADMIN only)."""
    enq = (
        db.query(Enquiry)
        .options(joinedload(Enquiry.property), joinedload(Enquiry.sender))
        .filter(Enquiry.id == enquiry_id)
        .first()
    )
    if not enq:
        raise HTTPException(status_code=404, detail="Enquiry not found")

    if enq.property.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to update this enquiry")

    enq.is_read = payload.is_read
    db.commit()
    db.refresh(enq)
    return _to_response(enq)
