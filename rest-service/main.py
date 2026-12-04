"""
══════════════════════════════════════════════════════════════════
 HouseIQ — Service REST Python (FastAPI)
 Version SOA — intégration complète avec le service SOAP Java

 Ce service est l'implémentation REST qui :
   1. Reçoit les requêtes HTTP/JSON du service SOAP Java (Skeleton)
   2. Charge le modèle ML Random Forest pré-entraîné
   3. Effectue la prédiction et retourne le prix en JSON

 Endpoints :
   GET  /           → Statut du service
   POST /predict    → Prédiction de prix (payload JSON)
   GET  /stats      → Statistiques du dataset
   GET  /neighborhoods → Liste des quartiers
   GET  /find-by-budget/{budget} → Recherche par budget

 Lancement :
   cd c:\\Users\\Islem\\Desktop\\9raya_ma7nona\\soa
   uvicorn rest-service.main:app --host 0.0.0.0 --port 8000 --reload
══════════════════════════════════════════════════════════════════
"""

import pickle
import sys
import os
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

# ── Chemins vers les fichiers du modèle ──────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
SOA_DIR     = os.path.dirname(BASE_DIR)
API_DIR     = os.path.join(SOA_DIR, "api")  # modèles dans le dossier api/ existant

# Fallback : chercher dans le dossier Downloads
DOWNLOADS_API = r"C:\Users\Islem\Downloads\housing_prices\housing_prices\api"

def find_api_dir():
    """Trouve le dossier api/ qui contient model.pkl."""
    for d in [API_DIR, DOWNLOADS_API]:
        if os.path.exists(os.path.join(d, "model.pkl")):
            return d
    raise FileNotFoundError(
        "model.pkl introuvable. Lancez d'abord train_and_save_model.py !"
    )

# ── FastAPI app ───────────────────────────────────────────────────
app = FastAPI(
    title       = "HouseIQ REST Service — SOA Layer",
    description = "Service REST Python qui expose le modèle ML de prédiction de prix "
                  "immobilier, appelé par le service SOAP Java (JAX-WS).",
    version     = "2.0.0",
    docs_url    = "/docs",    # Swagger UI → http://localhost:8000/docs
    redoc_url   = "/redoc",   # ReDoc      → http://localhost:8000/redoc
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["*"],
    allow_headers  = ["*"],
)

# ── Chargement du modèle au démarrage ────────────────────────────
print("=" * 60)
print("  HouseIQ REST Service — Démarrage")
print("=" * 60)

try:
    api_dir = find_api_dir()
    print(f"  [OK] Dossier api/ trouvé : {api_dir}")

    #with open(os.path.join(api_dir, "model.pkl"), "rb") as f:
     #   pipeline = pickle.load(f)
    #print("  [OK] Modèle ML chargé (Random Forest 510 arbres)")

    print("[1] Loading model.pkl...", flush=True)

    with open(os.path.join(api_dir, "model.pkl"), "rb") as f:
        pipeline = pickle.load(f)

    print("[1] Model loaded!", flush=True)

    print("[2] Loading columns.pkl...", flush=True)

    with open(os.path.join(api_dir, "columns.pkl"), "rb") as f:
        model_columns = pickle.load(f)

    print("[2] Columns loaded!", flush=True)

    print("[3] Loading training_data.pkl...", flush=True)

    with open(os.path.join(api_dir, "training_data.pkl"), "rb") as f:
        training_data = pickle.load(f)

    print("[3] Training data loaded!", flush=True)
    with open(os.path.join(api_dir, "columns.pkl"), "rb") as f:
        model_columns = pickle.load(f)
    print(f"  [OK] Colonnes chargées : {len(model_columns)} features")

    with open(os.path.join(api_dir, "training_data.pkl"), "rb") as f:
        training_data = pickle.load(f)
    print(f"  [OK] Données d'entraînement : {len(training_data)} maisons")
except Exception as e:
    print(f"  [ERREUR] {e}")
    pipeline = None
    model_columns = []
    training_data = None

print("=" * 60)
print("  Swagger UI  : http://localhost:8000/docs")
print("  ReDoc       : http://localhost:8000/redoc")
print("=" * 60)


# ══════════════════════════════════════════════════════════════════
#  MODÈLES PYDANTIC — Validation des données d'entrée/sortie
# ══════════════════════════════════════════════════════════════════

class HouseFeatures(BaseModel):
    """Caractéristiques d'une maison pour la prédiction."""
    # Paramètres numériques
    OverallQual:   int   = Field(5,    ge=1,  le=10,  description="Qualité générale (1-10)")
    FirstFlrSF:    Optional[int] = None
    SecondFlrSF:   Optional[int] = None
    GrLivArea:     int   = Field(1500, ge=200,        description="Surface habitable au-dessus du sol (sqft)")
    TotalBsmtSF:   int   = Field(800,  ge=0,          description="Surface totale du sous-sol (sqft)")
    YearBuilt:     int   = Field(2000, ge=1872, le=2024, description="Année de construction")
    YrSold:        int   = Field(2010, ge=2006, le=2024, description="Année de vente")
    GarageCars:    int   = Field(2,    ge=0,  le=5,   description="Capacité du garage (voitures)")
    FullBath:      int   = Field(2,    ge=0,          description="Salles de bain complètes")
    HalfBath:      int   = Field(0,    ge=0,          description="Demi-salles de bain")
    BsmtFullBath:  int   = Field(0,    ge=0,          description="SDB complètes au sous-sol")
    BsmtHalfBath:  int   = Field(0,    ge=0,          description="Demi-SDB au sous-sol")
    TotRmsAbvGrd:  int   = Field(7,    ge=1,          description="Nombre total de pièces (hors SDB)")
    Fireplaces:    int   = Field(1,    ge=0,          description="Nombre de cheminées")
    LotArea:       int   = Field(8500, ge=1000,       description="Surface du terrain (sqft)")
    GarageArea:    int   = Field(480,  ge=0,          description="Surface du garage (sqft)")
    OpenPorchSF:   int   = Field(40,   ge=0,          description="Surface du porche ouvert (sqft)")
    WoodDeckSF:    int   = Field(0,    ge=0,          description="Surface de la terrasse en bois (sqft)")
    EnclosedPorch: int   = Field(0,    ge=0)
    ScreenPorch:   int   = Field(0,    ge=0)
    SSSnPorch:     int   = Field(0,    ge=0)
    # Paramètres catégoriels
    Neighborhood:  str   = Field("NAmes",  description="Quartier")
    MSZoning:      str   = Field("RL",     description="Classification de zonage")
    HouseStyle:    str   = Field("1Story", description="Style de la maison")
    ExterQual:     str   = Field("TA",     description="Qualité extérieure (Ex/Gd/TA/Fa/Po)")
    KitchenQual:   str   = Field("TA",     description="Qualité de la cuisine")
    BsmtQual:      str   = Field("TA",     description="Qualité du sous-sol")
    Foundation:    str   = Field("PConc",  description="Type de fondation")
    CentralAir:    str   = Field("Y",      description="Climatisation centrale (Y/N)")
    SaleType:      str   = Field("WD",     description="Type de vente")
    SaleCondition: str   = Field("Normal", description="Condition de vente")

    class Config:
        json_schema_extra = {
            "example": {
                "OverallQual": 7,
                "GrLivArea": 1800,
                "TotalBsmtSF": 900,
                "YearBuilt": 2005,
                "YrSold": 2010,
                "GarageCars": 2,
                "FullBath": 2,
                "HalfBath": 0,
                "BsmtFullBath": 0,
                "BsmtHalfBath": 0,
                "TotRmsAbvGrd": 8,
                "Fireplaces": 1,
                "LotArea": 9000,
                "GarageArea": 500,
                "OpenPorchSF": 50,
                "WoodDeckSF": 0,
                "EnclosedPorch": 0,
                "ScreenPorch": 0,
                "SSSnPorch": 0,
                "Neighborhood": "CollgCr",
                "MSZoning": "RL",
                "HouseStyle": "2Story",
                "ExterQual": "Gd",
                "KitchenQual": "Gd",
                "BsmtQual": "Gd",
                "Foundation": "PConc",
                "CentralAir": "Y",
                "SaleType": "WD",
                "SaleCondition": "Normal"
            }
        }


class PredictionResponse(BaseModel):
    """Réponse de l'API de prédiction."""
    predicted_price: float
    summary: dict


# ══════════════════════════════════════════════════════════════════
#  FONCTION UTILITAIRE — Construction du DataFrame d'entrée
# ══════════════════════════════════════════════════════════════════

def build_input_df(features: HouseFeatures) -> pd.DataFrame:
    """
    Construit un DataFrame compatible avec le pipeline sklearn
    à partir des features reçues du service SOAP Java.
    """
    # Initialiser avec NaN pour toutes les colonnes attendues
    data = {col: [np.nan] for col in model_columns}
    df = pd.DataFrame(data)

    # Mapper les valeurs reçues
    mapping = {
        'OverallQual':  features.OverallQual,
        'GrLivArea':    features.GrLivArea,
        'TotalBsmtSF':  features.TotalBsmtSF,
        'YearBuilt':    features.YearBuilt,
        'YrSold':       features.YrSold,
        'GarageCars':   features.GarageCars,
        'FullBath':     features.FullBath,
        'HalfBath':     features.HalfBath,
        'BsmtFullBath': features.BsmtFullBath,
        'BsmtHalfBath': features.BsmtHalfBath,
        'TotRmsAbvGrd': features.TotRmsAbvGrd,
        'Fireplaces':   features.Fireplaces,
        'LotArea':      features.LotArea,
        'GarageArea':   features.GarageArea,
        'OpenPorchSF':  features.OpenPorchSF,
        'WoodDeckSF':   features.WoodDeckSF,
        'EnclosedPorch': features.EnclosedPorch,
        'ScreenPorch':  features.ScreenPorch,
        '3SsnPorch':    features.SSSnPorch,
        '1stFlrSF':     features.FirstFlrSF if features.FirstFlrSF is not None else features.GrLivArea,
        '2ndFlrSF':     features.SecondFlrSF if features.SecondFlrSF is not None else 0,
        # Catégoriels
        'Neighborhood':  features.Neighborhood,
        'MSZoning':      features.MSZoning,
        'HouseStyle':    features.HouseStyle,
        'ExterQual':     features.ExterQual,
        'KitchenQual':   features.KitchenQual,
        'BsmtQual':      features.BsmtQual,
        'Foundation':    features.Foundation,
        'CentralAir':    features.CentralAir,
        'SaleType':      features.SaleType,
        'SaleCondition': features.SaleCondition,
    }

    for col, val in mapping.items():
        if col in df.columns:
            df[col] = val

    # Features dérivées (feature engineering)
    df['TotalSF']      = features.TotalBsmtSF + features.GrLivArea
    df['TotalBath']    = (features.FullBath
                          + 0.5 * features.HalfBath
                          + features.BsmtFullBath
                          + 0.5 * features.BsmtHalfBath)
    df['HouseAge']     = features.YrSold - features.YearBuilt
    df['TotalPorchSF'] = (features.OpenPorchSF + features.WoodDeckSF
                          + features.EnclosedPorch + features.ScreenPorch
                          + features.SSSnPorch)

    return df


# ══════════════════════════════════════════════════════════════════
#  ENDPOINTS REST
# ══════════════════════════════════════════════════════════════════

@app.get("/", summary="Statut du service REST")
def root():
    """Vérifie que le service REST Python est opérationnel."""
    return {
        "status":  "HouseIQ REST Service is running",
        "version": "2.0.0 (SOA)",
        "model":   "Random Forest (510 arbres, max_depth=30)",
        "endpoints": {
            "predict":          "POST /predict",
            "stats":            "GET  /stats",
            "neighborhoods":    "GET  /neighborhoods",
            "find_by_budget":   "GET  /find-by-budget/{budget}",
            "swagger":          "GET  /docs",
        }
    }


@app.post("/predict", response_model=PredictionResponse,
          summary="Prédire le prix d'une maison",
          description="Reçoit les caractéristiques d'une maison et retourne le prix prédit "
                      "par le modèle Random Forest. Appelé par le service SOAP Java.")
def predict_price(features: HouseFeatures):
    """
    Endpoint principal de prédiction.
    Appelé par le Skeleton JAX-WS du service SOAP Java.
    """
    if pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle ML non disponible. Lancez train_and_save_model.py d'abord."
        )

    try:
        print(f"[REST] Requête de prédiction reçue :")
        print(f"  OverallQual={features.OverallQual}, GrLivArea={features.GrLivArea}, "
              f"YearBuilt={features.YearBuilt}")

        df           = build_input_df(features)
        prediction   = pipeline.predict(df)[0]
        house_age    = features.YrSold - features.YearBuilt
        total_sf     = features.TotalBsmtSF + features.GrLivArea

        print(f"  [ML] Prix prédit : ${prediction:,.2f}")

        return PredictionResponse(
            predicted_price = round(float(prediction), 2),
            summary = {
                "house_age":      house_age,
                "total_sf":       total_sf,
                "price_per_sqft": round(float(prediction) / total_sf, 2) if total_sf > 0 else 0,
                "overall_qual":   features.OverallQual,
                "neighborhood":   features.Neighborhood,
            }
        )

    except Exception as e:
        print(f"[REST ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats", summary="Statistiques du dataset")
def get_dataset_stats():
    """Retourne les statistiques globales du dataset d'entraînement."""
    if training_data is None:
        raise HTTPException(status_code=503, detail="Données indisponibles")
    return {
        "total_houses": len(training_data),
        "price_min":    int(training_data['SalePrice'].min()),
        "price_max":    int(training_data['SalePrice'].max()),
        "price_avg":    int(training_data['SalePrice'].mean()),
        "price_median": int(training_data['SalePrice'].median()),
        "features_count": len(model_columns),
        "model":        "Random Forest Regressor",
        "n_estimators": 510,
        "max_depth":    30,
    }


@app.get("/neighborhoods", summary="Liste des quartiers disponibles")
def get_neighborhoods():
    """Retourne la liste des quartiers présents dans le dataset."""
    if training_data is None:
        raise HTTPException(status_code=503, detail="Données indisponibles")
    return {
        "neighborhoods": sorted(training_data['Neighborhood'].dropna().unique().tolist())
    }


@app.get("/find-by-budget/{budget}", summary="Trouver des maisons par budget")
def find_by_budget(budget: float, tolerance: float = 0.15):
    """Trouve les maisons du dataset dans une fourchette de budget."""
    if training_data is None:
        raise HTTPException(status_code=503, detail="Données indisponibles")

    low  = budget * (1 - tolerance)
    high = budget * (1 + tolerance)
    matches = training_data[
        (training_data['SalePrice'] >= low) &
        (training_data['SalePrice'] <= high)
    ]

    if matches.empty:
        return {"houses": [], "count": 0, "message": "Aucune maison trouvée dans ce budget."}

    return {
        "count":       len(matches),
        "budget":      budget,
        "range":       {"min": low, "max": high},
        "price_range": {
            "min": int(matches['SalePrice'].min()),
            "max": int(matches['SalePrice'].max())
        },
        "avg_overall_quality": round(matches['OverallQual'].mean(), 1),
        "avg_living_area":     int(matches['GrLivArea'].mean()),
        "avg_year_built":      int(matches['YearBuilt'].mean()),
        "avg_bathrooms":       round(matches['FullBath'].mean(), 1),
        "avg_garage_cars":     round(matches['GarageCars'].mean(), 1),
        "top_neighborhoods":   matches['Neighborhood'].value_counts().head(5).to_dict(),
    }

