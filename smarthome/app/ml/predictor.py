"""
SmartHome — ML Predictor
Loads and reuses the existing trained Random Forest pipeline from api/model.pkl.
"""

import hashlib
import pickle
import numpy as np
import pandas as pd
from typing import Optional, Dict, Any, Tuple, List

from app.config import settings


class HousePricePredictor:
    """Wrapper around the existing trained sklearn pipeline."""

    def __init__(self):
        self.pipeline = None
        self.model_columns: list = []
        self.training_data: Optional[pd.DataFrame] = None
        self.model_name = "RandomForest"
        self.model_version = "unloaded"
        self._loaded = False

    def load(self) -> bool:
        """Load the pre-trained model and associated data."""
        try:
            with open(settings.ML_MODEL_PATH, "rb") as f:
                model_bytes = f.read()
                pipeline = pickle.loads(model_bytes)
            print(f"  [ML] ✓ Model loaded from {settings.ML_MODEL_PATH}")

            with open(settings.ML_COLUMNS_PATH, "rb") as f:
                model_columns = pickle.load(f)
            print(f"  [ML] ✓ Columns loaded: {len(model_columns)} features")

            with open(settings.ML_TRAINING_DATA_PATH, "rb") as f:
                training_data = pickle.load(f)
            print(f"  [ML] ✓ Training data loaded: {len(training_data)} rows")

            self.pipeline = pipeline
            self.model_columns = model_columns
            self.training_data = training_data
            model = pipeline.named_steps.get("model")
            self.model_name = type(model).__name__ if model is not None else "UnknownModel"
            self.model_version = "sha256:" + hashlib.sha256(model_bytes).hexdigest()[:16]
            self._loaded = True
            return True

        except FileNotFoundError as e:
            self._loaded = False
            print(f"  [ML] ✗ Model file not found: {e}")
            print(f"  [ML]   Run 'python train_and_save_model.py' first!")
            return False
        except Exception as e:
            self._loaded = False
            print(f"  [ML] ✗ Error loading model: {e}")
            return False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def build_input_df(self, features: Dict[str, Any]) -> pd.DataFrame:
        """Build a DataFrame compatible with the sklearn pipeline from feature dict."""
        # Initialize with NaN for all expected columns
        data = {col: [np.nan] for col in self.model_columns}
        df = pd.DataFrame(data)

        # Map input features to model columns
        mapping = {
            "OverallQual": features.get("OverallQual", 5),
            "GrLivArea": features.get("GrLivArea", 1500),
            "TotalBsmtSF": features.get("TotalBsmtSF", 800),
            "YearBuilt": features.get("YearBuilt", 2000),
            "YrSold": features.get("YrSold", 2010),
            "GarageCars": features.get("GarageCars", 2),
            "FullBath": features.get("FullBath", 2),
            "HalfBath": features.get("HalfBath", 0),
            "BsmtFullBath": features.get("BsmtFullBath", 0),
            "BsmtHalfBath": features.get("BsmtHalfBath", 0),
            "TotRmsAbvGrd": features.get("TotRmsAbvGrd", 7),
            "Fireplaces": features.get("Fireplaces", 1),
            "LotArea": features.get("LotArea", 8500),
            "GarageArea": features.get("GarageArea", 480),
            "OpenPorchSF": features.get("OpenPorchSF", 40),
            "WoodDeckSF": features.get("WoodDeckSF", 0),
            "EnclosedPorch": features.get("EnclosedPorch", 0),
            "ScreenPorch": features.get("ScreenPorch", 0),
            "3SsnPorch": features.get("SSSnPorch", 0),
            "1stFlrSF": features.get("FirstFlrSF") if features.get("FirstFlrSF") is not None else features.get("GrLivArea", 1500),
            "2ndFlrSF": features.get("SecondFlrSF") if features.get("SecondFlrSF") is not None else 0,
            # Categorical
            "Neighborhood": features.get("Neighborhood", "NAmes"),
            "MSZoning": features.get("MSZoning", "RL"),
            "HouseStyle": features.get("HouseStyle", "1Story"),
            "ExterQual": features.get("ExterQual", "TA"),
            "KitchenQual": features.get("KitchenQual", "TA"),
            "BsmtQual": features.get("BsmtQual", "TA"),
            "Foundation": features.get("Foundation", "PConc"),
            "CentralAir": features.get("CentralAir", "Y"),
            "SaleType": features.get("SaleType", "WD"),
            "SaleCondition": features.get("SaleCondition", "Normal"),
        }

        for col, val in mapping.items():
            if col in df.columns:
                df[col] = val

        # Feature engineering (same as train_and_save_model.py)
        total_bsmt = features.get("TotalBsmtSF", 800)
        gr_liv = features.get("GrLivArea", 1500)
        df["TotalSF"] = total_bsmt + gr_liv
        df["TotalBath"] = (
            features.get("FullBath", 2)
            + 0.5 * features.get("HalfBath", 0)
            + features.get("BsmtFullBath", 0)
            + 0.5 * features.get("BsmtHalfBath", 0)
        )
        df["HouseAge"] = features.get("YrSold", 2010) - features.get("YearBuilt", 2000)
        df["TotalPorchSF"] = (
            features.get("OpenPorchSF", 40)
            + features.get("WoodDeckSF", 0)
            + features.get("EnclosedPorch", 0)
            + features.get("ScreenPorch", 0)
            + features.get("SSSnPorch", 0)
        )

        return df

    def predict(self, features: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
        """
        Predict house price from features dict.
        Returns (predicted_price, summary_dict).
        """
        if not self._loaded:
            raise RuntimeError("Model not loaded. Call load() first.")

        df = self.build_input_df(features)
        prediction = float(self.pipeline.predict(df)[0])

        total_sf = features.get("TotalBsmtSF", 800) + features.get("GrLivArea", 1500)
        house_age = features.get("YrSold", 2010) - features.get("YearBuilt", 2000)

        summary = {
            "house_age": house_age,
            "total_sf": total_sf,
            "price_per_sqft": round(prediction / total_sf, 2) if total_sf > 0 else 0,
            "overall_qual": features.get("OverallQual", 5),
            "neighborhood": features.get("Neighborhood", "NAmes"),
        }

        return round(prediction, 2), summary

    def get_similar_properties_stats(
        self,
        overall_qual: int,
        gr_liv_area: int,
        neighborhood: str,
    ) -> Tuple[Optional[float], int]:
        """
        Find similar properties from training data and return avg price + count.
        """
        if self.training_data is None:
            return None, 0

        td = self.training_data
        # Filter by quality range (±1), area range (±30%), and neighborhood
        qual_mask = (td["OverallQual"] >= overall_qual - 1) & (td["OverallQual"] <= overall_qual + 1)
        area_low = gr_liv_area * 0.7
        area_high = gr_liv_area * 1.3
        area_mask = (td["GrLivArea"] >= area_low) & (td["GrLivArea"] <= area_high)

        # Try with neighborhood first
        neighborhood_mask = td["Neighborhood"] == neighborhood
        matches = td[qual_mask & area_mask & neighborhood_mask]

        # If too few matches, relax neighborhood constraint
        if len(matches) < 5:
            matches = td[qual_mask & area_mask]

        if matches.empty:
            return None, 0

        avg_price = float(matches["SalePrice"].mean())
        return round(avg_price, 2), len(matches)

    def get_feature_importance(self, features: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """
        Try to compute SHAP feature importance values.
        Returns None if SHAP is not available or fails.
        """
        try:
            import shap

            df = self.build_input_df(features)

            # Get the preprocessor and model from the pipeline
            preprocessor = self.pipeline.named_steps["preprocessor"]
            model = self.pipeline.named_steps["model"]

            # Transform the input
            X_transformed = preprocessor.transform(df)

            # Get feature names after transformation
            try:
                feature_names = preprocessor.get_feature_names_out()
            except Exception:
                feature_names = [f"feature_{i}" for i in range(X_transformed.shape[1])]

            # Compute SHAP values
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X_transformed)

            # Get top 10 most important features
            if hasattr(shap_values, 'shape') and len(shap_values.shape) == 2:
                importance = shap_values[0]
            else:
                importance = np.array(shap_values).flatten()

            # Create feature importance list
            feat_imp = []
            for i, name in enumerate(feature_names):
                if i < len(importance):
                    feat_imp.append({
                        "feature": str(name),
                        "importance": float(abs(importance[i])),
                        "direction": "positive" if importance[i] > 0 else "negative",
                        "shap_value": float(importance[i]),
                    })

            # Sort by absolute importance, take top 10
            feat_imp.sort(key=lambda x: x["importance"], reverse=True)
            return feat_imp[:10]

        except ImportError:
            print("  [ML] SHAP not installed, skipping feature importance")
            return None
        except Exception as e:
            print(f"  [ML] SHAP computation failed: {e}")
            return None


# ── Singleton instance ──
predictor = HousePricePredictor()
