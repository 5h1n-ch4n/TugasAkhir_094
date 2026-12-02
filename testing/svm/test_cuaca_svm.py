"""
Pengujian SVM cuaca (SVC + SVR) — metode selaras train_svm.py:
- Split temporal 80/20
- GridSearchCV + StratifiedKFold pada SVC
- SVR per target; MAE/RMSE pada hold-out
"""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR

from config import FEATURE_COLS, REGRESSION_TARGETS

pytestmark = pytest.mark.slow


MIN_ACCURACY = 0.35
MIN_F1_WEIGHTED = 0.30
MAX_MAE_SUHU = 8.0


def _temporal_split(df):
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()
    return train_df, test_df


def test_svc_gridsearch_temporal_holdout(cuaca_supervised_frame):
    df = cuaca_supervised_frame
    if df["target_class"].nunique() < 2:
        pytest.skip("Kurang dari 2 kelas cuaca.")

    train_df, test_df = _temporal_split(df)
    X_train = train_df[FEATURE_COLS]
    y_train = train_df["target_class"]
    X_test = test_df[FEATURE_COLS]
    y_test = test_df["target_class"]

    min_class = y_train.value_counts().min()
    n_splits = max(2, min(5, int(min_class)))

    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("svc", SVC(probability=False, random_state=42)),
    ])
    param_grid = {
        "svc__kernel": ["rbf", "linear"],
        "svc__C": [1.0, 10.0],
        "svc__gamma": ["scale"],
        "svc__class_weight": ["balanced", None],
    }
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    grid = GridSearchCV(pipe, param_grid, cv=cv, scoring="f1_weighted", n_jobs=1)
    grid.fit(X_train, y_train)

    best = grid.best_params_
    final = Pipeline([
        ("scaler", StandardScaler()),
        ("svc", SVC(
            kernel=best["svc__kernel"],
            C=best["svc__C"],
            gamma=best["svc__gamma"],
            class_weight=best["svc__class_weight"],
            probability=True,
            random_state=42,
        )),
    ])
    final.fit(X_train, y_train)
    y_pred = final.predict(X_test)

    acc = accuracy_score(y_test, y_pred)
    f1w = f1_score(y_test, y_pred, average="weighted", zero_division=0)

    assert acc >= MIN_ACCURACY, f"Akurasi SVC hold-out terlalu rendah: {acc:.3f}"
    assert f1w >= MIN_F1_WEIGHTED, f"F1 weighted terlalu rendah: {f1w:.3f}"
    proba = final.predict_proba(X_test)
    assert proba.shape[0] == len(X_test)
    assert np.allclose(proba.sum(axis=1), 1.0, atol=1e-5)


def test_svr_regression_holdout(cuaca_supervised_frame):
    df = cuaca_supervised_frame
    train_df, test_df = _temporal_split(df)
    X_train = train_df[FEATURE_COLS]
    X_test = test_df[FEATURE_COLS]

    for target in REGRESSION_TARGETS:
        y_tr = train_df[f"target_{target}"]
        y_te = test_df[f"target_{target}"]
        if target == "hujan":
            svr = SVR(kernel="rbf", C=100.0, gamma="scale", epsilon=0.1)
        elif target == "kecepatan_angin":
            svr = SVR(kernel="linear", C=1.0, epsilon=0.1)
        else:
            svr = SVR(kernel="linear", C=100.0, epsilon=0.1)
        pipe = Pipeline([("scaler", StandardScaler()), ("svr", svr)])
        pipe.fit(X_train, y_tr)
        preds = pipe.predict(X_test)
        mae = mean_absolute_error(y_te, preds)
        rmse = float(np.sqrt(mean_squared_error(y_te, preds)))
        assert np.isfinite(mae) and np.isfinite(rmse)
        if target == "suhu":
            assert mae <= MAX_MAE_SUHU, f"MAE suhu terlalu besar: {mae:.3f}"
