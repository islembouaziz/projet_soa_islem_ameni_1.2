"""
SmartHome — AI Price Advisor Router
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_replica_db
from app.schemas.advisor import AdvisorRequest, AdvisorResponse
from app.services.advisor import evaluate_price
from app.ml.predictor import predictor

router = APIRouter(prefix="/api/v1/advisor", tags=["AI Price Advisor"])


@router.post("/evaluate", response_model=AdvisorResponse)
def evaluate_asking_price(
    payload: AdvisorRequest,
    db: Session = Depends(get_replica_db),
):
    """
    Evaluate a seller's asking price by comparing:
      - Seller asking price
      - ML predicted price (Random Forest)
      - Average price of similar properties in the database
    Includes SHAP feature importance when available.
    """
    if not predictor.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="ML model is not loaded. Run train_and_save_model.py first.",
        )

    return evaluate_price(payload, db)
