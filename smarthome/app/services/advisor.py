"""
SmartHome — AI Price Advisor Service
Compares seller asking price against ML predicted price and similar properties
stored in PostgreSQL (and training dataset fallback), with SHAP explainability.
"""

from typing import Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.property import Property, PropertyStatus
from app.ml.predictor import predictor
from app.schemas.advisor import AdvisorRequest, AdvisorResponse


def evaluate_price(request: AdvisorRequest, db: Session) -> AdvisorResponse:
    """
    Evaluate a property's asking price against:
      1. ML predicted price (Random Forest)
      2. Average price of similar properties in the PostgreSQL database
         (with fallback to training dataset if DB has < 3 similar properties)
    """
    features: Dict[str, Any] = {
        "OverallQual": request.OverallQual,
        "GrLivArea": request.GrLivArea,
        "TotalBsmtSF": request.TotalBsmtSF,
        "YearBuilt": request.YearBuilt,
        "YrSold": request.YrSold,
        "GarageCars": request.GarageCars,
        "FullBath": request.FullBath,
        "HalfBath": request.HalfBath,
        "BsmtFullBath": request.BsmtFullBath,
        "BsmtHalfBath": request.BsmtHalfBath,
        "TotRmsAbvGrd": request.TotRmsAbvGrd,
        "Fireplaces": request.Fireplaces,
        "LotArea": request.LotArea,
        "Neighborhood": request.Neighborhood,
        "ExterQual": request.ExterQual,
        "KitchenQual": request.KitchenQual,
    }

    # If property_id is provided, enrich features from the stored Property record
    prop: Optional[Property] = None
    if request.property_id is not None:
        prop = db.query(Property).filter(Property.id == request.property_id).first()
        if prop:
            features["GrLivArea"] = int(prop.surface)
            if prop.overall_qual:
                features["OverallQual"] = prop.overall_qual
            if prop.year_built:
                features["YearBuilt"] = prop.year_built
            if prop.garage_cars is not None:
                features["GarageCars"] = prop.garage_cars
            if prop.total_basement_sf is not None:
                features["TotalBsmtSF"] = int(prop.total_basement_sf)
            if prop.lot_area:
                features["LotArea"] = int(prop.lot_area)
            if prop.location:
                features["Neighborhood"] = prop.location

    # 1. ML Prediction
    predicted_price, _ = predictor.predict(features)

    # 2. Similar properties in PostgreSQL
    surface_val = features["GrLivArea"]
    similar_query = db.query(Property).filter(
        Property.status == PropertyStatus.AVAILABLE,
        Property.surface >= surface_val * 0.70,
        Property.surface <= surface_val * 1.30,
    )
    neighborhood = features.get("Neighborhood")
    if neighborhood:
        similar_query = similar_query.filter(Property.location.ilike(neighborhood))
    if features.get("OverallQual") is not None:
        similar_query = similar_query.filter(
            Property.overall_qual >= features["OverallQual"] - 1,
            Property.overall_qual <= features["OverallQual"] + 1,
        )
    if request.property_id is not None:
        similar_query = similar_query.filter(Property.id != request.property_id)

    db_similar = similar_query.all()
    if len(db_similar) >= 3:
        similar_avg = round(sum(p.asking_price for p in db_similar) / len(db_similar), 2)
        similar_count = len(db_similar)
    else:
        # Fallback to training data statistics
        similar_avg, similar_count = predictor.get_similar_properties_stats(
            overall_qual=features["OverallQual"],
            gr_liv_area=features["GrLivArea"],
            neighborhood=features["Neighborhood"],
        )

    # 3. Compare asking price vs predicted price
    asking = request.asking_price
    diff_pct = round(((asking - predicted_price) / predicted_price) * 100, 2)

    if diff_pct < -8.0:
        evaluation = "BELOW_MARKET"
        evaluation_label = "Price below estimated market value"
        recommendation = (
            f"Your asking price (${asking:,.0f}) is {abs(diff_pct):.1f}% below the ML estimated "
            f"market value (${predicted_price:,.0f}). This may attract quick offers, or you could "
            f"consider raising your price closer to ${predicted_price:,.0f}."
        )
    elif diff_pct > 8.0:
        evaluation = "ABOVE_MARKET"
        evaluation_label = "Price above estimated market value"
        recommendation = (
            f"Your asking price (${asking:,.0f}) is {diff_pct:.1f}% above the ML estimated "
            f"market value (${predicted_price:,.0f}). Properties priced significantly above market "
            f"value may take longer to sell unless justified by unique renovations or location."
        )
    else:
        evaluation = "AT_MARKET"
        evaluation_label = "Price close to estimated market value"
        recommendation = (
            f"Your asking price (${asking:,.0f}) is well-aligned with the ML estimated market "
            f"value (${predicted_price:,.0f}, difference of {diff_pct:+.1f}%). This is a competitive "
            f"and realistic market price."
        )

    if similar_avg is not None:
        comparable_difference_pct = ((asking - similar_avg) / similar_avg) * 100 if similar_avg else 0
        recommendation += (
            f" Comparable properties average ${similar_avg:,.0f}; your asking price is "
            f"{comparable_difference_pct:+.1f}% relative to that average."
        )

    suggested_range = {
        "min": round(predicted_price * 0.94, 2),
        "max": round(predicted_price * 1.06, 2),
    }

    # 4. SHAP Explainability
    feature_importance = predictor.get_feature_importance(features)
    shap_available = feature_importance is not None

    return AdvisorResponse(
        asking_price=asking,
        predicted_price=predicted_price,
        similar_properties_avg=similar_avg,
        similar_properties_count=similar_count,
        evaluation=evaluation,
        evaluation_label=evaluation_label,
        price_difference_pct=diff_pct,
        recommendation=recommendation,
        suggested_price_range=suggested_range,
        feature_importance=feature_importance,
        shap_available=shap_available,
    )
