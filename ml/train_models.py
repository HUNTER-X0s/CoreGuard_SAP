from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import softmax

FEATURE_COLUMNS: list[str] = [
    "nested_loop_depth",
    "obsolete_table_density",
    "standard_table_mutations",
    "select_star_count",
    "unreleased_api_count",
    "missing_auth_checks",
    "dynamic_sql_risk",
    "lines_of_code",
    "error_burst_rate",
    "memory_ratio",
    "lock_wait_events",
    "rfc_timeout_count",
]

FEATURE_LABELS: dict[str, str] = {
    "nested_loop_depth": "Nested SELECT-in-LOOP Depth",
    "obsolete_table_density": "Obsolete S/4 Table Density",
    "standard_table_mutations": "Direct Standard-Table Writes",
    "select_star_count": "Unrestricted SELECT * Count",
    "unreleased_api_count": "Unreleased SAP API Calls",
    "missing_auth_checks": "Missing Auth / DCL Controls",
    "dynamic_sql_risk": "Dynamic SQL Injection Surface",
    "lines_of_code": "ABAP Object Size (LOC)",
    "error_burst_rate": "Basis Log Error Burst Rate",
    "memory_ratio": "EM/Heap Memory Ratio",
    "lock_wait_events": "Enqueue / DB Lock Waits",
    "rfc_timeout_count": "RFC / Work-Process Timeouts",
}

RISK_TIERS: list[str] = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def _stratified_split_indices(
    y: np.ndarray, test_ratio: float = 0.2, seed: int = 42
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    train_parts: list[np.ndarray] = []
    test_parts: list[np.ndarray] = []
    for cls in np.unique(y):
        idx = np.where(y == cls)[0]
        rng.shuffle(idx)
        n_test = max(1, int(round(len(idx) * test_ratio)))
        test_parts.append(idx[:n_test])
        train_parts.append(idx[n_test:])
    train_idx = np.concatenate(train_parts)
    test_idx = np.concatenate(test_parts)
    rng.shuffle(train_idx)
    rng.shuffle(test_idx)
    return train_idx, test_idx


def _stratified_kfold_indices(y: np.ndarray, n_splits: int = 5, seed: int = 42) -> list[tuple[np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(seed)
    folds: list[list[np.ndarray]] = [[] for _ in range(n_splits)]
    for cls in np.unique(y):
        idx = np.where(y == cls)[0]
        rng.shuffle(idx)
        for fold_i, chunk in enumerate(np.array_split(idx, n_splits)):
            folds[fold_i].append(chunk)
    fold_arrays = [np.concatenate(parts) for parts in folds]
    splits: list[tuple[np.ndarray, np.ndarray]] = []
    for k in range(n_splits):
        val_idx = fold_arrays[k]
        tr_idx = np.concatenate([fold_arrays[j] for j in range(n_splits) if j != k])
        splits.append((tr_idx, val_idx))
    return splits


def _macro_f1(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int = 4) -> float:
    f1s: list[float] = []
    for c in range(num_classes):
        tp = float(np.sum((y_true == c) & (y_pred == c)))
        fp = float(np.sum((y_true != c) & (y_pred == c)))
        fn = float(np.sum((y_true == c) & (y_pred != c)))
        denom = 2.0 * tp + fp + fn
        f1s.append((2.0 * tp / denom) if denom > 0 else 0.0)
    return float(np.mean(f1s))


def _binary_roc_auc(y_bin: np.ndarray, scores: np.ndarray) -> float:
    pos = scores[y_bin == 1]
    neg = scores[y_bin == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    # Mann-Whitney U equivalence via vectorized pairwise comparison
    cmp = (pos[:, None] > neg[None, :]).astype(float) + 0.5 * (pos[:, None] == neg[None, :]).astype(float)
    return float(np.mean(cmp))


def _macro_roc_auc_ovr(y_true: np.ndarray, probs: np.ndarray, num_classes: int = 4) -> float:
    aucs = [_binary_roc_auc((y_true == c).astype(int), probs[:, c]) for c in range(num_classes)]
    return float(np.mean(aucs))


def _fit_temperature_scaler(raw_scores: np.ndarray, y_true: np.ndarray) -> float:
    """Fit positive temperature scalar on log-probabilities using SciPy L-BFGS-B."""
    eps = 1e-12
    logits = np.log(np.clip(raw_scores, eps, 1.0))

    def nll(temp_arr: np.ndarray) -> float:
        temp = float(temp_arr[0])
        scaled = softmax(logits / max(temp, 0.1), axis=1)
        chosen = np.clip(scaled[np.arange(len(y_true)), y_true], eps, 1.0)
        return float(-np.mean(np.log(chosen)))

    res = minimize(nll, x0=np.array([1.0]), bounds=[(0.35, 3.0)], method="L-BFGS-B")
    return round(float(res.x[0]), 4)


def generate_sap_corpus(n_samples: int = 1800, seed: int = 42) -> pd.DataFrame:
    """Generate a realistic, non-linear SAP S/4HANA code + Basis telemetry corpus."""
    rng = np.random.default_rng(seed)
    archetype = rng.choice([0, 1, 2, 3], size=n_samples, p=[0.24, 0.28, 0.27, 0.21])

    nested_loop_depth = np.where(
        archetype == 0,
        0,
        np.where(
            archetype == 1,
            rng.integers(0, 2, n_samples),
            np.where(archetype == 2, rng.integers(1, 4, n_samples), rng.integers(2, 5, n_samples)),
        ),
    )
    obsolete_table_density = np.clip(
        np.where(
            archetype == 0,
            rng.normal(0.1, 0.25, n_samples),
            np.where(
                archetype == 1,
                rng.normal(4.5, 2.2, n_samples),
                np.where(archetype == 2, rng.normal(12.5, 4.0, n_samples), rng.normal(21.0, 5.5, n_samples)),
            ),
        ),
        0.0,
        45.0,
    )
    standard_table_mutations = np.where(
        archetype == 0,
        0,
        np.where(
            archetype == 1,
            rng.binomial(1, 0.12, n_samples),
            np.where(archetype == 2, rng.integers(1, 4, n_samples), rng.integers(2, 8, n_samples)),
        ),
    )
    select_star_count = np.where(
        archetype == 0,
        0,
        np.where(
            archetype == 1,
            rng.integers(0, 3, n_samples),
            np.where(archetype == 2, rng.integers(1, 5, n_samples), rng.integers(2, 8, n_samples)),
        ),
    )
    unreleased_api_count = np.where(
        archetype == 0,
        0,
        np.where(
            archetype == 1,
            rng.integers(0, 3, n_samples),
            np.where(archetype == 2, rng.integers(2, 6, n_samples), rng.integers(3, 10, n_samples)),
        ),
    )
    missing_auth_checks = np.where(
        archetype == 0,
        0,
        np.where(archetype == 1, rng.binomial(1, 0.35, n_samples), rng.binomial(1, 0.80, n_samples)),
    )
    dynamic_sql_risk = np.where(
        archetype <= 1,
        0,
        np.where(archetype == 2, rng.binomial(1, 0.30, n_samples), rng.integers(0, 3, n_samples)),
    )
    lines_of_code = np.clip(
        np.where(
            archetype == 0,
            rng.normal(75, 25, n_samples),
            np.where(
                archetype == 1,
                rng.normal(180, 60, n_samples),
                np.where(archetype == 2, rng.normal(380, 120, n_samples), rng.normal(620, 180, n_samples)),
            ),
        ),
        15,
        2200,
    ).astype(int)

    error_burst_rate = np.clip(
        np.where(
            archetype == 0,
            rng.exponential(0.3, n_samples),
            np.where(
                archetype == 1,
                rng.normal(2.5, 1.5, n_samples),
                np.where(archetype == 2, rng.normal(10.5, 4.5, n_samples), rng.normal(32.0, 10.0, n_samples)),
            ),
        ),
        0.0,
        120.0,
    )
    memory_ratio = np.clip(
        np.where(
            archetype == 0,
            rng.normal(0.24, 0.08, n_samples),
            np.where(
                archetype == 1,
                rng.normal(0.48, 0.12, n_samples),
                np.where(archetype == 2, rng.normal(0.76, 0.14, n_samples), rng.normal(1.03, 0.12, n_samples)),
            ),
        ),
        0.05,
        1.45,
    )
    lock_wait_events = np.where(
        archetype == 0,
        0,
        np.where(
            archetype == 1,
            rng.integers(0, 2, n_samples),
            np.where(archetype == 2, rng.integers(1, 6, n_samples), rng.integers(5, 18, n_samples)),
        ),
    )
    rfc_timeout_count = np.where(
        archetype <= 1,
        0,
        np.where(archetype == 2, rng.integers(0, 4, n_samples), rng.integers(3, 14, n_samples)),
    )

    latent_risk = (
        7.5 * nested_loop_depth
        + 1.35 * obsolete_table_density
        + 11.5 * standard_table_mutations
        + 3.2 * select_star_count
        + 4.4 * unreleased_api_count
        + 4.5 * missing_auth_checks
        + 8.0 * dynamic_sql_risk
        + 0.015 * lines_of_code
        + 0.62 * error_burst_rate
        + 26.0 * np.maximum(0.0, memory_ratio - 0.35)
        + 2.4 * lock_wait_events
        + 2.8 * rfc_timeout_count
        + rng.normal(0.0, 3.2, n_samples)
    )

    risk_label = np.where(
        latent_risk < 22.0,
        "LOW",
        np.where(latent_risk < 64.0, "MEDIUM", np.where(latent_risk < 132.0, "HIGH", "CRITICAL")),
    )

    remediation_hours = np.clip(
        1.2
        + 0.34 * latent_risk
        + 1.8 * (nested_loop_depth * np.maximum(1, standard_table_mutations))
        + 0.012 * lines_of_code
        + rng.normal(0.0, 1.4, n_samples),
        1.5,
        96.0,
    )

    return pd.DataFrame(
        {
            "nested_loop_depth": nested_loop_depth,
            "obsolete_table_density": np.round(obsolete_table_density, 2),
            "standard_table_mutations": standard_table_mutations,
            "select_star_count": select_star_count,
            "unreleased_api_count": unreleased_api_count,
            "missing_auth_checks": missing_auth_checks,
            "dynamic_sql_risk": dynamic_sql_risk,
            "lines_of_code": lines_of_code,
            "error_burst_rate": np.round(error_burst_rate, 2),
            "memory_ratio": np.round(memory_ratio, 3),
            "lock_wait_events": lock_wait_events,
            "rfc_timeout_count": rfc_timeout_count,
            "risk_tier": risk_label,
            "remediation_hours": np.round(remediation_hours, 2),
        }
    )


def train_and_persist(base_dir: Path | None = None) -> dict[str, Any]:
    """Train LightGBM Risk Classifier + Effort Regressor with 5-fold CV and SciPy temperature calibration."""
    root = base_dir or Path(__file__).resolve().parents[1]
    data_dir = root / "ml" / "data"
    artifacts_dir = root / "ml" / "artifacts"
    data_dir.mkdir(parents=True, exist_ok=True)
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    corpus_path = data_dir / "sap_migration_corpus.csv"
    df = generate_sap_corpus(n_samples=1800, seed=42)
    df.to_csv(corpus_path, index=False)

    X = df[FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    y_risk_str = df["risk_tier"]
    tier_to_idx = {tier: idx for idx, tier in enumerate(RISK_TIERS)}
    y_risk = y_risk_str.map(tier_to_idx).to_numpy(dtype=np.int64)
    y_hours = df["remediation_hours"].to_numpy(dtype=np.float64)

    train_idx, test_idx = _stratified_split_indices(y_risk, test_ratio=0.20, seed=42)
    X_train, X_test = X[train_idx], X[test_idx]
    y_risk_train, y_risk_test = y_risk[train_idx], y_risk[test_idx]
    y_hr_train, y_hr_test = y_hours[train_idx], y_hours[test_idx]

    clf_params: dict[str, Any] = {
        "objective": "multiclass",
        "num_class": len(RISK_TIERS),
        "metric": "multi_logloss",
        "learning_rate": 0.06,
        "num_leaves": 24,
        "max_depth": 6,
        "feature_fraction": 0.9,
        "num_threads": 2,
        "seed": 42,
        "verbose": -1,
    }
    reg_params: dict[str, Any] = {
        "objective": "regression",
        "metric": "l1",
        "learning_rate": 0.06,
        "num_leaves": 24,
        "max_depth": 6,
        "feature_fraction": 0.9,
        "num_threads": 2,
        "seed": 42,
        "verbose": -1,
    }

    # 5-fold Stratified CV + OOF probabilities for SciPy temperature calibration
    oof_probs = np.zeros((len(X_train), len(RISK_TIERS)), dtype=np.float64)
    cv_f1_scores: list[float] = []
    for tr_i, val_i in _stratified_kfold_indices(y_risk_train, n_splits=5, seed=42):
        fold_ds = lgb.Dataset(X_train[tr_i], label=y_risk_train[tr_i], feature_name=FEATURE_COLUMNS)
        fold_booster = lgb.train(clf_params, fold_ds, num_boost_round=100)
        val_probs = fold_booster.predict(X_train[val_i])
        oof_probs[val_i] = val_probs
        cv_f1_scores.append(_macro_f1(y_risk_train[val_i], np.argmax(val_probs, axis=1)))

    temperature = _fit_temperature_scaler(oof_probs, y_risk_train)

    full_clf_ds = lgb.Dataset(X_train, label=y_risk_train, feature_name=FEATURE_COLUMNS)
    clf_booster = lgb.train(clf_params, full_clf_ds, num_boost_round=120)

    raw_test_probs = clf_booster.predict(X_test)
    logits = np.log(np.clip(raw_test_probs, 1e-12, 1.0))
    y_prob_risk = softmax(logits / temperature, axis=1)
    y_pred_risk = np.argmax(y_prob_risk, axis=1)

    full_reg_ds = lgb.Dataset(X_train, label=y_hr_train, feature_name=FEATURE_COLUMNS)
    reg_booster = lgb.train(reg_params, full_reg_ds, num_boost_round=120)
    y_pred_hours = reg_booster.predict(X_test)

    risk_model_path = artifacts_dir / "risk_model.joblib"
    effort_model_path = artifacts_dir / "effort_model.joblib"
    joblib.dump(
        {
            "booster_str": clf_booster.model_to_string(),
            "temperature": temperature,
            "feature_columns": FEATURE_COLUMNS,
            "risk_tiers": RISK_TIERS,
        },
        risk_model_path,
    )
    joblib.dump(
        {
            "booster_str": reg_booster.model_to_string(),
            "feature_columns": FEATURE_COLUMNS,
        },
        effort_model_path,
    )

    raw_importances = clf_booster.feature_importance(importance_type="gain").astype(float)
    norm_importances = raw_importances / max(float(raw_importances.sum()), 1.0)
    feature_importances = {
        feat: round(float(imp), 4) for feat, imp in zip(FEATURE_COLUMNS, norm_importances, strict=True)
    }

    accuracy = float(np.mean(y_pred_risk == y_risk_test))
    f1_macro = _macro_f1(y_risk_test, y_pred_risk)
    roc_auc_ovr = _macro_roc_auc_ovr(y_risk_test, y_prob_risk)
    mae_hours = float(np.mean(np.abs(y_hr_test - y_pred_hours)))
    ss_res = float(np.sum((y_hr_test - y_pred_hours) ** 2))
    ss_tot = float(np.sum((y_hr_test - np.mean(y_hr_test)) ** 2))
    r2_hours = 1.0 - (ss_res / max(ss_tot, 1e-9))

    risk_sha = hashlib.sha256(risk_model_path.read_bytes()).hexdigest()
    effort_sha = hashlib.sha256(effort_model_path.read_bytes()).hexdigest()

    metrics: dict[str, Any] = {
        "model_version": "coreguard-lgbm-v1.0.0",
        "trained_at": datetime.now(UTC).isoformat(),
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "calibration_temperature": temperature,
        "class_distribution": {k: int(v) for k, v in y_risk_str.value_counts().items()},
        "accuracy": round(accuracy, 4),
        "f1_macro": round(f1_macro, 4),
        "cv_f1_macro_mean": round(float(np.mean(cv_f1_scores)), 4),
        "roc_auc_ovr": round(roc_auc_ovr, 4),
        "mae_hours": round(mae_hours, 3),
        "r2_hours": round(r2_hours, 4),
        "feature_importances": feature_importances,
        "artifact_hashes": {
            "risk_model_sha256": risk_sha,
            "effort_model_sha256": effort_sha,
        },
    }

    metrics_path = artifacts_dir / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    summary = train_and_persist()
    print(json.dumps(summary, indent=2))
