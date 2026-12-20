"""Chronological ML Ensemble Trainer (CatBoost + LightGBM + XGBoost + Quantile + Classifier)."""

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from catboost import CatBoostRegressor
import joblib
from lightgbm import LGBMClassifier, LGBMRegressor
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sqlalchemy.orm import Session
from xgboost import XGBRegressor

from app.ml.dataset_builder import FEATURE_COLUMNS, build_training_dataframe

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "cricket_iq_ensemble.joblib"


def train_and_save_ensemble(db: Session, model_path: Path = MODEL_PATH) -> dict[str, Any]:
    """Train CatBoost, LightGBM, XGBoost, Quantile & Classifier models chronologically."""
    df = build_training_dataframe(db)
    if len(df) < 30:
        raise ValueError(
            f"Need at least 30 chronological player-match rows to train ML ensemble (found {len(df)})."
        )

    df["match_date_utc"] = pd.to_datetime(df["match_date_utc"], utc=True)
    df = df.sort_values(["match_date_utc", "match_id"]).reset_index(drop=True)
    X = df[FEATURE_COLUMNS].astype(np.float32)
    y = df["actual_fantasy_points"].astype(np.float32)
    y_cls = df["is_high_score"].astype(int)

    n = len(df)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    X_train, y_train = X.iloc[:train_end], y.iloc[:train_end]
    X_val, y_val = X.iloc[train_end:val_end], y.iloc[train_end:val_end]
    X_test, y_test = X.iloc[val_end:], y.iloc[val_end:]
    y_cls_train = y_cls.iloc[:train_end]

    # Model A: CatBoost Regressor
    cat_model = CatBoostRegressor(
        iterations=160,
        depth=5,
        learning_rate=0.05,
        random_seed=42,
        verbose=0,
    )
    cat_model.fit(X_train, y_train)

    # Model B: LightGBM Regressor
    lgbm_model = LGBMRegressor(
        n_estimators=160,
        max_depth=5,
        learning_rate=0.05,
        random_state=42,
        verbose=-1,
        n_jobs=2,
    )
    lgbm_model.fit(X_train, y_train)

    # Model C: XGBoost Regressor
    xgb_model = XGBRegressor(
        n_estimators=160,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.85,
        random_state=42,
        n_jobs=2,
    )
    xgb_model.fit(X_train, y_train)

    # Validation-based inverse-MAE ensemble weights
    val_maes = {
        "catboost": max(float(mean_absolute_error(y_val, cat_model.predict(X_val))), 1.0),
        "lightgbm": max(float(mean_absolute_error(y_val, lgbm_model.predict(X_val))), 1.0),
        "xgboost": max(float(mean_absolute_error(y_val, xgb_model.predict(X_val))), 1.0),
    }
    inv = {k: 1.0 / v for k, v in val_maes.items()}
    inv_sum = sum(inv.values())
    weights = {k: round(v / inv_sum, 4) for k, v in inv.items()}

    # Model D: High-Score Probability Classifier (>= 60 pts)
    cls_model = None
    if len(np.unique(y_cls_train)) >= 2:
        cls_model = LGBMClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.05,
            random_state=42,
            verbose=-1,
            n_jobs=2,
        )
        cls_model.fit(X_train, y_cls_train)

    # Model E: Quantile Regressors (P10 / P50 / P90)
    q10_model = LGBMRegressor(objective="quantile", alpha=0.10, n_estimators=120, max_depth=4, verbose=-1, random_state=42, n_jobs=2)
    q50_model = LGBMRegressor(objective="quantile", alpha=0.50, n_estimators=120, max_depth=4, verbose=-1, random_state=42, n_jobs=2)
    q90_model = LGBMRegressor(objective="quantile", alpha=0.90, n_estimators=120, max_depth=4, verbose=-1, random_state=42, n_jobs=2)
    q10_model.fit(X_train, y_train)
    q50_model.fit(X_train, y_train)
    q90_model.fit(X_train, y_train)

    # Evaluate all models on strictly held-out chronological Test set
    p_cat = cat_model.predict(X_test)
    p_lgbm = lgbm_model.predict(X_test)
    p_xgb = xgb_model.predict(X_test)
    p_ens = (
        weights["catboost"] * p_cat
        + weights["lightgbm"] * p_lgbm
        + weights["xgboost"] * p_xgb
    )

    def eval_preds(preds: np.ndarray) -> dict[str, float | None]:
        spearman = pd.Series(preds).rank().corr(pd.Series(y_test.values).rank(), method="pearson")
        return {
            "mae": round(float(mean_absolute_error(y_test, preds)), 2),
            "rmse": round(float(root_mean_squared_error(y_test, preds)), 2),
            "r2": round(float(r2_score(y_test, preds)), 3),
            "spearman": round(float(spearman), 3) if pd.notna(spearman) else None,
        }

    importances = sorted(
        [
            {"feature": col, "importance": round(float(imp), 2)}
            for col, imp in zip(FEATURE_COLUMNS, lgbm_model.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )[:8]

    metrics = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_rows": n,
        "train_rows": len(X_train),
        "val_rows": len(X_val),
        "test_rows": len(X_test),
        "ensemble_weights": weights,
        "test_metrics": {
            "catboost": eval_preds(p_cat),
            "lightgbm": eval_preds(p_lgbm),
            "xgboost": eval_preds(p_xgb),
            "ensemble": eval_preds(p_ens),
        },
        "top_features": importances,
    }

    bundle = {
        "catboost": cat_model,
        "lightgbm": lgbm_model,
        "xgboost": xgb_model,
        "classifier": cls_model,
        "q10": q10_model,
        "q50": q50_model,
        "q90": q90_model,
        "weights": weights,
        "feature_columns": FEATURE_COLUMNS,
        "metrics": metrics,
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    load_ensemble_bundle.cache_clear()
    return metrics


@lru_cache(maxsize=1)
def load_ensemble_bundle(model_path: str = str(MODEL_PATH)) -> dict[str, Any] | None:
    p = Path(model_path)
    if not p.exists():
        return None
    return joblib.load(p)


def predict_player_ml(features: dict[str, float]) -> dict[str, float] | None:
    """Predict expected points, P10/P50/P90, and high-score probability using saved ensemble."""
    bundle = load_ensemble_bundle()
    if not bundle:
        return None

    X = pd.DataFrame([[features[c] for c in bundle["feature_columns"]]], columns=bundle["feature_columns"]).astype(np.float32)
    w = bundle["weights"]
    exp_pts = (
        w["catboost"] * float(bundle["catboost"].predict(X)[0])
        + w["lightgbm"] * float(bundle["lightgbm"].predict(X)[0])
        + w["xgboost"] * float(bundle["xgboost"].predict(X)[0])
    )
    p10 = float(bundle["q10"].predict(X)[0])
    p50 = float(bundle["q50"].predict(X)[0])
    p90 = float(bundle["q90"].predict(X)[0])
    cls_prob = (
        float(bundle["classifier"].predict_proba(X)[0][1])
        if bundle["classifier"] is not None
        else float(np.clip(exp_pts / 100.0, 0.05, 0.75))
    )
    return {
        "ml_expected_points": round(max(0.0, exp_pts), 2),
        "ml_p10": round(max(0.0, p10), 2),
        "ml_p50": round(max(0.0, p50), 2),
        "ml_p90": round(max(0.0, p90), 2),
        "ml_high_score_prob": round(float(np.clip(cls_prob, 0.0, 1.0)), 3),
    }
