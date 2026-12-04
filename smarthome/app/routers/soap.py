"""
SmartHome — SOAP Bridge Router
Provides REST endpoints that proxy to the existing Java JAX-WS SOAP service on port 7000.
"""

from fastapi import APIRouter, HTTPException

from app.schemas.prediction import PredictionRequest
from app.services.soap_bridge import check_soap_status, call_soap_predict

router = APIRouter(prefix="/api/v1/soap", tags=["SOAP/XML Integration"])


@router.get("/status")
async def soap_status():
    """Check connectivity and status of the Java JAX-WS SOAP service."""
    return await check_soap_status()


@router.post("/predict")
async def soap_predict(payload: PredictionRequest):
    """Forward a price prediction request to the Java JAX-WS SOAP service."""
    features = payload.model_dump(exclude={"property_id"})
    try:
        return await call_soap_predict(features)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="SOAP service is unavailable or returned an invalid response.",
        )
