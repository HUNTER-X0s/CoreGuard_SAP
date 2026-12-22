from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
from scipy.special import softmax

from backend.app.config import get_settings
from backend.app.schemas import FeatureAttribution, MLFeatureVector, MLPredictionResult, RiskTier
from ml.train_models import FEATURE_COLUMNS, FEATURE_LABELS, RISK_TIERS, train_and_persist

FEATURE_REFERENCE_SCALE: dict[str, float] = {
    "nested_loop_depth": 3.0,
    "obsolete_table_density": 20.0,
    "standard_table_mutations": 4.0,
    "select_star_count": 4.0,
    "unreleased_api_count": 5.0,
    "missing_auth_checks": 1.0,
    "dynamic_sql_risk": 2.0,
    "lines_of_code": 600.0,
    "error_burst_rate": 30.0,
    "memory_ratio": 1.0,
    "lock_wait_events": 10.0,
    "rfc_timeout_count": 8.0,
}


class LoadedMLBundle:
    def __init__(self, artifacts_dir: Path) -> None:
        risk_path = artifacts_dir / "risk_model.joblib"
        effort_path = artifacts_dir / "effort_model.joblib"
        metrics_path = artifacts_dir / "metrics.json"

        if not (risk_path.exists() and effort_path.exists() and metrics_path.exists()):
            train_and_persist(artifacts_dir.parents[1])

        risk_bundle = joblib.load(risk_path)
        effort_bundle = joblib.load(effort_path)
        self.risk_model = lgb.Booster(model_str=risk_bundle["booster_str"])
        self.effort_model = lgb.Booster(model_str=effort_bundle["booster_str"])
        self.temperature: float = float(risk_bundle.get("temperature", 1.0))
        self.feature_columns: list[str] = risk_bundle.get("feature_columns", FEATURE_COLUMNS)
        self.risk_tiers: list[str] = risk_bundle.get("risk_tiers", RISK_TIERS)
        self.metrics: dict[str, Any] = json.loads(metrics_path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def get_ml_bundle() -> LoadedMLBundle:
    settings = get_settings()
    return LoadedMLBundle(settings.ml_artifacts_dir)


def predict_migration_and_risk(features: MLFeatureVector) -> MLPredictionResult:
    """Run real LightGBM risk classification + effort regression + gain-based feature attribution."""
    bundle = get_ml_bundle()
    payload = features.model_dump()
    row = np.array([[float(payload[col]) for col in bundle.feature_columns]], dtype=np.float64)

    raw_probs = bundle.risk_model.predict(row)[0]
    logits = np.log(np.clip(raw_probs, 1e-12, 1.0))
    probs = softmax(logits / max(bundle.temperature, 0.1))

    best_idx = int(np.argmax(probs))
    risk_tier: RiskTier = bundle.risk_tiers[best_idx]  # type: ignore[assignment]
    prob_map = {
        tier: round(float(prob), 4) for tier, prob in zip(bundle.risk_tiers, probs, strict=True)
    }

    predicted_hours = max(1.5, round(float(bundle.effort_model.predict(row)[0]), 1))
    automated_hours = max(0.5, round(predicted_hours * 0.25, 1))
    hours_saved = max(0.5, round(predicted_hours - automated_hours, 1))

    sorted_probs = np.sort(probs)[::-1]
    margin = float(sorted_probs[0] - (sorted_probs[1] if len(sorted_probs) > 1 else 0.0))
    raw_confidence = 0.65 * float(sorted_probs[0]) + 0.35 * min(1.0, margin + 0.35)
    confidence_score = round(min(0.99, max(0.52, raw_confidence)), 3)

    raw_imp = bundle.risk_model.feature_importance(importance_type="gain").astype(float)
    norm_imp = raw_imp / max(float(raw_imp.sum()), 1.0)

    attributions: list[FeatureAttribution] = []
    for col, imp in zip(bundle.feature_columns, norm_imp, strict=True):
        val = float(payload[col])
        scale = FEATURE_REFERENCE_SCALE.get(col, 1.0)
        scaled_activation = min(1.5, val / max(scale, 1e-6))
        contribution = round(float(imp * (0.25 + 0.75 * scaled_activation)), 4)
        attributions.append(
            FeatureAttribution(
                feature=col,
                label=FEATURE_LABELS.get(col, col),
                value=round(val, 3),
                importance=round(float(imp), 4),
                contribution_score=contribution,
            )
        )

    attributions.sort(key=lambda item: item.contribution_score, reverse=True)

    return MLPredictionResult(
        risk_tier=risk_tier,
        risk_probabilities=prob_map,
        predicted_remediation_hours=predicted_hours,
        estimated_hours_saved=hours_saved,
        confidence_score=confidence_score,
        feature_attributions=attributions[:8],
        model_version=str(bundle.metrics.get("model_version", "coreguard-lgbm-v1.0.0")),
        holdout_metrics={
            "accuracy": bundle.metrics.get("accuracy"),
            "f1_macro": bundle.metrics.get("f1_macro"),
            "roc_auc_ovr": bundle.metrics.get("roc_auc_ovr"),
            "mae_hours": bundle.metrics.get("mae_hours"),
            "r2_hours": bundle.metrics.get("r2_hours"),
        },
    )
