"""Pengujian SVC PLTS — GroupKFold + GridSearchCV (f1_macro), split temporal."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

PIPELINE_PLTS = Path(__file__).resolve().parents[2] / "pipelines" / "plts-offgrid"
DATASET_CSV = PIPELINE_PLTS / "data" / "plts_dataset.csv"

pytestmark = pytest.mark.slow

MIN_ACC = 0.25
MIN_F1_MACRO = 0.20


def _plts_feature_cols():
    spec = importlib.util.spec_from_file_location(
        "plts_common_under_test", PIPELINE_PLTS / "common.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FEATURE_COLS


def _ensure_plts_dataset() -> None:
    if DATASET_CSV.exists():
        df = pd.read_csv(DATASET_CSV, nrows=5)
        if len(df) >= 5:
            return
    subprocess.run(
        [sys.executable, "generate_data.py"],
        cwd=PIPELINE_PLTS,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [sys.executable, "preprocess.py"],
        cwd=PIPELINE_PLTS,
        check=True,
        capture_output=True,
    )


def test_plts_svc_groupkfold_holdout():
    _ensure_plts_dataset()
    assert DATASET_CSV.exists(), "Dataset PLTS belum tersedia"

    FEATURE_COLS = _plts_feature_cols()
    df = pd.read_csv(DATASET_CSV)
    if len(df) < 200:
        pytest.skip("Dataset PLTS terlalu kecil.")

    parts = []
    for _label, group in df.groupby("label"):
        take = min(len(group), 600)
        parts.append(group.sample(n=take, random_state=42))
    df = pd.concat(parts, ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["day"] = df["timestamp"].dt.floor("D")
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:]

    X_train = train_df[FEATURE_COLS]
    y_train = train_df["label"].astype(int)
    X_test = test_df[FEATURE_COLS]
    y_test = test_df["label"].astype(int)
    groups = train_df["day"]

    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("svc", SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=42)),
    ])
    param_grid = {"svc__C": [1.0, 10.0], "svc__gamma": ["scale", 0.05]}
    n_groups = max(2, min(5, groups.nunique()))
    cv = GroupKFold(n_splits=n_groups)
    cv_splits = list(cv.split(X_train, y_train, groups))
    grid = GridSearchCV(pipe, param_grid, cv=cv_splits, scoring="f1_macro", n_jobs=1)
    grid.fit(X_train, y_train)

    model = grid.best_estimator_
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1m = f1_score(y_test, y_pred, average="macro", zero_division=0)

    assert acc >= MIN_ACC, f"Akurasi PLTS: {acc:.3f}"
    assert f1m >= MIN_F1_MACRO, f"F1 macro PLTS: {f1m:.3f}"
    proba = model.predict_proba(X_test)
    assert proba.shape[0] == len(X_test)
