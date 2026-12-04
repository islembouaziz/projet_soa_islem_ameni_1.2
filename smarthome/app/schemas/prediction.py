"""
SmartHome — Prediction Schemas (Pydantic)
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    """Input features for ML price prediction.
    Maps to the existing Kaggle Ames Iowa features used by the trained model.
    """
    # Core features
    OverallQual: int = Field(5, ge=1, le=10, description="Overall material and finish quality (1-10)")
    GrLivArea: int = Field(1500, ge=200, description="Above ground living area (sq ft)")
    TotalBsmtSF: int = Field(800, ge=0, description="Total basement area (sq ft)")
    YearBuilt: int = Field(2000, ge=1872, le=2026, description="Year built")
    YrSold: int = Field(2010, ge=2006, le=2026, description="Year sold")
    GarageCars: int = Field(2, ge=0, le=5, description="Garage capacity (cars)")
    FullBath: int = Field(2, ge=0, description="Full bathrooms")
    HalfBath: int = Field(0, ge=0, description="Half bathrooms")
    BsmtFullBath: int = Field(0, ge=0, description="Basement full bathrooms")
    BsmtHalfBath: int = Field(0, ge=0, description="Basement half bathrooms")
    TotRmsAbvGrd: int = Field(7, ge=1, description="Total rooms above ground")
    Fireplaces: int = Field(1, ge=0, description="Number of fireplaces")
    LotArea: int = Field(8500, ge=1000, description="Lot area (sq ft)")
    GarageArea: int = Field(480, ge=0, description="Garage area (sq ft)")
    OpenPorchSF: int = Field(40, ge=0, description="Open porch area (sq ft)")
    WoodDeckSF: int = Field(0, ge=0, description="Wood deck area (sq ft)")
    EnclosedPorch: int = Field(0, ge=0)
    ScreenPorch: int = Field(0, ge=0)
    SSSnPorch: int = Field(0, ge=0)
    FirstFlrSF: Optional[int] = None
    SecondFlrSF: Optional[int] = None

    # Categorical features
    Neighborhood: str = Field("NAmes", description="Neighborhood")
    MSZoning: str = Field("RL", description="Zoning classification")
    HouseStyle: str = Field("1Story", description="House style")
    ExterQual: str = Field("TA", description="Exterior quality (Ex/Gd/TA/Fa/Po)")
    KitchenQual: str = Field("TA", description="Kitchen quality")
    BsmtQual: str = Field("TA", description="Basement quality")
    Foundation: str = Field("PConc", description="Foundation type")
    CentralAir: str = Field("Y", description="Central air (Y/N)")
    SaleType: str = Field("WD", description="Sale type")
    SaleCondition: str = Field("Normal", description="Sale condition")

    # Optional: link to a property
    property_id: Optional[int] = None


class PredictionResponse(BaseModel):
    id: int
    predicted_price: float
    model_name: str
    model_version: str
    property_id: Optional[int] = None
    summary: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class PredictionHistoryResponse(BaseModel):
    items: list
    total: int
