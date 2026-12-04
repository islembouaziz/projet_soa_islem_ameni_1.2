"""
SmartHome — ML Predictions Router
Exposes price prediction using the existing trained Random Forest model
and tracks prediction history in PostgreSQL.
"""

import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db, get_replica_db
from app.models.prediction import Prediction
from app.models.property import Property
from app.models.user import User, UserRole
from app.schemas.prediction import PredictionRequest, PredictionResponse, PredictionHistoryResponse
from app.ml.predictor import predictor
from app.services.auth import get_optional_user

router = APIRouter(prefix="/api/v1/predictions", tags=["ML Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict_price(
    payload: PredictionRequest,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """
    Predict house price using the trained Random Forest pipeline
    and store the prediction record in PostgreSQL.
    Note: The AI prediction is a recommendation only; the seller decides the final asking price.
    """
    if not predictor.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="ML model is not loaded. Run train_and_save_model.py first.",
        )

    features = payload.model_dump(exclude={"property_id"})
    predicted_price, summary = predictor.predict(features)

    # Optionally update property's predicted_price if property_id is given
    if payload.property_id is not None:
        prop = db.query(Property).filter(Property.id == payload.property_id).first()
        if not prop:
            raise HTTPException(status_code=404, detail="Referenced property_id not found")
        if current_user is None:
            raise HTTPException(status_code=401, detail="Authentication is required to update a property")
        if prop.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Not authorized to update this property")
        prop.predicted_price = predicted_price

    record = Prediction(
        property_id=payload.property_id,
        predicted_price=predicted_price,
        model_name=predictor.model_name,
        model_version=predictor.model_version,
        features_json=json.dumps(features),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return PredictionResponse(
        id=record.id,
        predicted_price=record.predicted_price,
        model_name=record.model_name,
        model_version=record.model_version,
        property_id=record.property_id,
        summary=summary,
        created_at=record.created_at,
    )


@router.get("/history", response_model=PredictionHistoryResponse)
def get_prediction_history(
    property_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_replica_db),
):
    """Retrieve ML prediction history from PostgreSQL."""
    query = db.query(Prediction).order_by(Prediction.created_at.desc())
    if property_id is not None:
        query = query.filter(Prediction.property_id == property_id)

    total = query.count()
    records = query.limit(limit).all()

    items = [
        {
            "id": r.id,
            "property_id": r.property_id,
            "predicted_price": r.predicted_price,
            "model_name": r.model_name,
            "model_version": r.model_version,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]
    return PredictionHistoryResponse(items=items, total=total)
