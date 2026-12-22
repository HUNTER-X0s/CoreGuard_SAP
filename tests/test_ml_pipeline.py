from __future__ import annotations

from pathlib import Path

from backend.app.engines.ml_predictor import predict_migration_and_risk
from backend.app.schemas import MLFeatureVector
from ml.train_models import train_and_persist


def test_ml_training_and_holdout_metrics(tmp_path: Path) -> None:
    metrics = train_and_persist(base_dir=tmp_path)
    assert metrics["dataset_rows"] == 1800
    assert metrics["accuracy"] >= 0.85
    assert metrics["f1_macro"] >= 0.85
    assert metrics["roc_auc_ovr"] >= 0.94
    assert metrics["r2_hours"] >= 0.85
    assert (tmp_path / "ml" / "artifacts" / "risk_model.joblib").exists()
    assert (tmp_path / "ml" / "artifacts" / "effort_model.joblib").exists()


def test_ml_inference_differentiates_low_and_critical_risk() -> None:
    low_vec = MLFeatureVector(
        nested_loop_depth=0,
        obsolete_table_density=0.0,
        standard_table_mutations=0,
        select_star_count=0,
        unreleased_api_count=0,
        missing_auth_checks=0,
        dynamic_sql_risk=0,
        lines_of_code=45,
        error_burst_rate=0.0,
        memory_ratio=0.22,
        lock_wait_events=0,
        rfc_timeout_count=0,
    )
    crit_vec = MLFeatureVector(
        nested_loop_depth=3,
        obsolete_table_density=24.0,
        standard_table_mutations=4,
        select_star_count=5,
        unreleased_api_count=6,
        missing_auth_checks=1,
        dynamic_sql_risk=1,
        lines_of_code=620,
        error_burst_rate=35.0,
        memory_ratio=1.08,
        lock_wait_events=10,
        rfc_timeout_count=8,
    )
    low_pred = predict_migration_and_risk(low_vec)
    crit_pred = predict_migration_and_risk(crit_vec)

    assert low_pred.risk_tier in {"LOW", "MEDIUM"}
    assert crit_pred.risk_tier in {"HIGH", "CRITICAL"}
    assert crit_pred.predicted_remediation_hours > low_pred.predicted_remediation_hours
    assert abs(sum(crit_pred.risk_probabilities.values()) - 1.0) < 0.02
    assert len(crit_pred.feature_attributions) >= 5
