"""Blackbox: keluaran THI, stres panas, dan normalisasi prediksi."""

from __future__ import annotations

import json
from pathlib import Path

import data_service


def test_thi_known_reference():
    thi = data_service.calculate_thi(30.0, 70.0)
    assert isinstance(thi, float)
    assert 70.0 < thi < 90.0


def test_heat_stress_levels():
    nyaman = data_service.evaluate_heat_stress(28.0, 65.0)
    assert nyaman["level"] == "success"
    bahaya = data_service.evaluate_heat_stress(32.0, 85.0)
    assert bahaya["level"] == "danger"
    assert "100%" in bahaya["fan"] or "PENUH" in bahaya["fan"]


def test_normalize_prediction_minimal_payload():
    raw = {
        "predicted_class": "Cerah",
        "probabilities_pct": {"Cerah": 80.0, "Berawan": 20.0},
        "forecast_values": {"suhu": 29.5, "kelembapan": 70.0, "hujan": 0.0, "kecepatan_angin": 5.0},
    }
    norm = data_service.normalize_prediction(raw)
    assert norm is not None
    assert norm.get("predicted_class") == "Cerah"
    assert norm["forecast"]["suhu"] == 29.5


def test_models_available_reflects_disk(project_root):
    status = data_service.models_available()
    assert isinstance(status, dict)
    for key in ("classifier", "regressor", "meta"):
        assert key in status
        assert isinstance(status[key], bool)
