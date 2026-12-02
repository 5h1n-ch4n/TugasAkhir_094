"""Verifikasi artefak model terlatih (joblib) dapat dimuat dan memprediksi."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pytest

PROJECT = Path(__file__).resolve().parents[2]
CUACA_MODELS = PROJECT / "pipelines" / "cuaca-simulasi" / "models"
PLTS_MODELS = PROJECT / "pipelines" / "plts-offgrid" / "models"

from config import FEATURE_COLS  # noqa: E402 — path cuaca-simulasi via conftest


@pytest.fixture
def sample_feature_vector():
    return {
        "suhu": 29.0,
        "kelembapan": 72.0,
        "tekanan": 1010.0,
        "cahaya": 15000.0,
        "hujan": 0.0,
        "kecepatan_angin": 4.0,
        "temp_change_1h": 0.2,
        "humidity_change_1h": -1.0,
        "pressure_change_1h": 0.1,
        "rain_sum_3h": 0.0,
        "temp_avg_3h": 28.8,
        "humidity_avg_3h": 73.0,
    }


def test_cuaca_classifier_pkl(sample_feature_vector):
    path = CUACA_MODELS / "svm_classifier.pkl"
    if not path.exists():
        pytest.skip("svm_classifier.pkl belum ada — jalankan train_svm.py terlebih dahulu.")
    model = joblib.load(path)
    row = np.array([[sample_feature_vector[c] for c in FEATURE_COLS]])
    pred = model.predict(row)
    assert pred.shape == (1,)
    proba = model.predict_proba(row)
    assert proba.shape[1] == len(model.classes_)


def test_cuaca_regressor_pkl(sample_feature_vector):
    path = CUACA_MODELS / "svm_regressor.pkl"
    if not path.exists():
        pytest.skip("svm_regressor.pkl belum ada.")
    models = joblib.load(path)
    row = np.array([[sample_feature_vector[c] for c in FEATURE_COLS]])
    for target, pipe in models.items():
        val = float(pipe.predict(row)[0])
        assert np.isfinite(val), target


def test_cuaca_model_meta_json():
    path = CUACA_MODELS / "model_meta.json"
    if not path.exists():
        pytest.skip("model_meta.json belum ada.")
    meta = json.loads(path.read_text(encoding="utf-8"))
    assert "svc_metrics" in meta
    assert "features" in meta
    assert meta["features"] == FEATURE_COLS


def test_plts_classifier_pkl():
    path = PLTS_MODELS / "plts_svm_classifier.pkl"
    if not path.exists():
        pytest.skip("plts_svm_classifier.pkl belum ada.")
    import sys

    plts_dir = str(PROJECT / "pipelines" / "plts-offgrid")
    if plts_dir not in sys.path:
        sys.path.insert(0, plts_dir)
    from common import FEATURE_COLS as PLTS_FEATURES

    model = joblib.load(path)
    row = np.zeros((1, len(PLTS_FEATURES)))
    row[0, 0] = 12.5  # V
    row[0, 2] = 85.0  # P
    pred = model.predict(row)
    assert pred.shape == (1,)
