"""API routes for ML Ensemble training and diagnostics."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.ml.ensemble_trainer import load_ensemble_bundle, train_and_save_ensemble

router = APIRouter()


@router.get("/ml/status", tags=["ML Ensemble"])
def get_ml_status() -> dict[str, Any]:
    """Return trained CatBoost/LightGBM/XGBoost ensemble status and test metrics."""
    bundle = load_ensemble_bundle()
    if not bundle:
        return {"trained": False, "metrics": None}
    return {"trained": True, "metrics": bundle["metrics"]}


@router.post("/ml/train", status_code=status.HTTP_201_CREATED, tags=["ML Ensemble"])
def train_ml_ensemble(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Train chronological CatBoost + LightGBM + XGBoost + Quantile + Classifier ensemble."""
    try:
        metrics = train_and_save_ensemble(db)
        return {"trained": True, "metrics": metrics}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
