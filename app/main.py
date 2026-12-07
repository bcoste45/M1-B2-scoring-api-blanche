"""Pyrenex Risk API — entry point.

TODO — Complete the routes /info and /predict.
"""
from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request, status
from fastapi import Depends
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.middleware import LoggingMiddleware
from app.schemas import HealthResponse, LoanApplication, Prediction

# --- Loguru configuration ---------------------------------------------------

LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

logger.remove()
logger.add(sys.stderr, level="INFO", colorize=True)
logger.add(
    LOGS_DIR / "api.log",
    rotation="10 MB",
    retention="7 days",
    compression="gz",
    serialize=True,
    enqueue=True,
    level="INFO",
)


# --- Lifespan ---------------------------------------------------------------

MODELS_DIR = Path(__file__).parent.parent / "models"
MODEL_PATH = MODELS_DIR / "pyrenex_risk_v2.joblib"
META_PATH = MODELS_DIR / "pyrenex_risk_v2.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model + metadata at startup, release at shutdown."""
    if not MODEL_PATH.exists():
        raise RuntimeError(f"Model file not found at {MODEL_PATH}")
    if not META_PATH.exists():
        raise RuntimeError(f"Metadata file not found at {META_PATH}")

    app.state.model = joblib.load(MODEL_PATH)
    app.state.metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
    logger.info(
        "Model loaded: {name} {version}",
        name=app.state.metadata["model_name"],
        version=app.state.metadata["model_version"],
    )
    yield
    app.state.model = None
    logger.info("Model released")


app = FastAPI(
    title="Pyrenex Risk API",
    version="0.1.0",
    description="API serving the Pyrenex Crédit credit-risk scoring model.",
    lifespan=lifespan,
)
app.add_middleware(LoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],   # liste explicite, jamais "*" en prod
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer(auto_error=False)  # pré-câblage Swagger, aucune vérification

# --- Routes -----------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness check."""
    if not hasattr(app.state, "model") or app.state.model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return HealthResponse(status="ok")


@app.get("/info")
async def info() -> dict:
    """Expose loaded model + API version metadata."""
    logger.debug("info")
    return {        
        "model_name": app.state.metadata["model_name"],              # "pyrenex_risk_v2"
        "model_version": app.state.metadata["model_version"],        # "v2.0.0"
        "created_at": app.state.metadata["created_at"],
        "sklearn_version": app.state.metadata["sklearn_version"],
        "dataset_sha256": app.state.metadata["dataset_sha256"],
        "metrics_holdout": app.state.metadata["metrics_holdout"],                            
        "api_version": app.version,                                  # "0.1.0"
    }

@app.post("/predict", response_model=Prediction, dependencies=[Depends(bearer_scheme)], status_code=status.HTTP_200_OK)
async def predict(application: LoanApplication, request: Request) -> Prediction:
    """Predict default risk for one loan application.

    TODO — Implement:
      1. Convert application to a single-row DataFrame
      2. Call model.predict() and model.predict_proba() (app.state.model)
      3. Return Prediction with request_id from request.state

      POST /predict : 
      body strict avec au moins une borne sur un champ numérique 
      (par exemple gt=0 sur loan_amnt) ; 
      retourne {"prediction": 0|1, "probability": float, "model_version": str, "request_id": str} ; 
      422 sur entrée invalide, 
      500 sur erreur modèle. 
    """
    # TODO — Implement (cf. mini-cours 01_FastAPI_Pydantic_ml_essentiel.md)
    #Convert application to a single-row DataFrame
    df = pd.DataFrame([application.model_dump()])
    # Call model.predict() and model.predict_proba() 
    pred = app.state.model.predict(df)[0]
    proba = app.state.model.predict_proba(df)[0][1]

    return Prediction(
        prediction=pred,
        probability= round(proba,4),
        model_version=app.state.metadata["model_version"],
        request_id= request.state.request_id
    )
    raise NotImplementedError("Implement /predict endpoint")
