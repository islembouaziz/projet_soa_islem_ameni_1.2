"""
SmartHome — AI Price Advisor Schemas
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AdvisorRequest(BaseModel):
    """Request to evaluate a property's asking price."""
    property_id: Optional[int] = None
    asking_price: float = Field(..., gt=0)

    # ML Features (if no property_id provided)
    OverallQual: int = Field(5, ge=1, le=10)
    GrLivArea: int = Field(1500, ge=200)
    TotalBsmtSF: int = Field(800, ge=0)
    YearBuilt: int = Field(2000, ge=1872)
    YrSold: int = Field(2010, ge=2006)
    GarageCars: int = Field(2, ge=0, le=5)
    FullBath: int = Field(2, ge=0)
    HalfBath: int = Field(0, ge=0)
    BsmtFullBath: int = Field(0, ge=0)
    BsmtHalfBath: int = Field(0, ge=0)
    TotRmsAbvGrd: int = Field(7, ge=1)
    Fireplaces: int = Field(1, ge=0)
    LotArea: int = Field(8500, ge=1000)
    Neighborhood: str = Field("NAmes")
    ExterQual: str = Field("TA")
    KitchenQual: str = Field("TA")


class AdvisorResponse(BaseModel):
    """AI Price Advisor evaluation result."""
    asking_price: float
    predicted_price: float
    similar_properties_avg: Optional[float] = None
    similar_properties_count: int = 0

    # Evaluation
    evaluation: str  # BELOW_MARKET, AT_MARKET, ABOVE_MARKET
    evaluation_label: str  # Human-readable label
    price_difference_pct: float  # % difference from predicted

    # Recommendation
    recommendation: str
    suggested_price_range: Dict[str, float]  # {"min": ..., "max": ...}

    # Feature importance (SHAP if available)
    feature_importance: Optional[List[Dict[str, Any]]] = None
    shap_available: bool = False

    # Disclaimer
    disclaimer: str = (
        "This evaluation is based on a Random Forest model trained on the Ames, Iowa housing "
        "dataset. It is a recommendation only. The seller decides the final asking price. "
        "Predictions may not be accurate for properties outside the training data's market."
    )
