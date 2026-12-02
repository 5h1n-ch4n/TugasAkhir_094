"""
Inferensi SVM per jam untuk stasiun AWS_TPST_VC.

Mengambil data terbaru, menyusun 12 fitur, lalu memprediksi cuaca dan nilai
numerik pada t+1. Hasil disimpan ke `models/latest_prediction.json` dan ditulis
ke node Firebase `predictions/AWS_TPST_VC` bila kredensial tersedia.

Jalankan:
    python predict.py
"""

from __future__ import annotations

import json
import os

import joblib
import numpy as np
import pandas as pd

try:
    from firebase_admin import db
except ImportError:  # pragma: no cover - dependensi opsional
    db = None

from config import (
    FEATURE_COLS,
    FIREBASE_PREDICTION_PATH,
    LATEST_PREDICTION_JSON,
    MODEL_META_JSON,
    MODELS_DIR,
    REGRESSION_TARGETS,
    SCALER_PKL,
    STATION_ID,
    STATION_LOCATION,
    STATION_OBJECT,
    SVM_CLASSIFIER_PKL,
    SVM_REGRESSOR_PKL,
    build_recommendation,
)
from preprocess import build_hourly_features, clean_dataframe, fetch_raw_data, init_firebase


def run_hourly_prediction() -> dict:
    """Jalankan inferensi SVM untuk satu jam ke depan."""
    if not os.path.exists(SVM_CLASSIFIER_PKL):
        raise FileNotFoundError(
            "Model belum dilatih. Jalankan 'python train_svm.py' terlebih dahulu."
        )

    svc_model = joblib.load(SVM_CLASSIFIER_PKL)
    svr_models = joblib.load(SVM_REGRESSOR_PKL)
    with open(MODEL_META_JSON, "r", encoding="utf-8") as handle:
        meta = json.load(handle)

    # Ambil riwayat terbaru (cukup untuk konteks 3 jam + 1 jam ke depan).
    raw_df = fetch_raw_data(limit=500)
    clean_df = clean_dataframe(raw_df)
    hourly_df = build_hourly_features(clean_df)

    if hourly_df.empty:
        raise RuntimeError("Data per jam tidak mencukupi untuk menyusun konteks 3 jam.")

    latest_row = hourly_df.iloc[[-1]].copy()
    current_time = latest_row.index[0]
    target_time = current_time + pd.Timedelta(hours=1)

    X_latest = latest_row[FEATURE_COLS].copy()
    if X_latest.isna().any().any():
        X_latest = X_latest.fillna(hourly_df[FEATURE_COLS].median())

    pred_class = str(svc_model.predict(X_latest)[0])
    proba_arr = svc_model.predict_proba(X_latest)[0]
    probabilities = {
        str(cls): round(float(prob) * 100.0, 2)
        for cls, prob in zip(svc_model.classes_, proba_arr)
    }

    pred_numeric = {}
    bounds = meta.get("train_bounds", {})
    for target in REGRESSION_TARGETS:
        val = float(svr_models[target].predict(X_latest)[0])
        if target in bounds:
            val = float(np.clip(val, bounds[target]["min"], bounds[target]["max"]))
        if target == "hujan" and val < 0.05:
            val = 0.0
        pred_numeric[target] = round(val, 2)

    rec_result = build_recommendation(pred_class, pred_numeric)

    payload = {
        "station_id": STATION_ID,
        "station_location": STATION_LOCATION,
        "object_type": STATION_OBJECT,
        "data_source": "Visual Crossing Weather API (riil)",
        "observation_time": current_time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "forecast_time": target_time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "predicted_class": pred_class,
        "probabilities_pct": probabilities,
        "forecast_values": pred_numeric,
        "thi_forecast": rec_result["thi_forecast"],
        "heat_stress_status": rec_result["heat_stress_status"],
        "fan_recommendation": rec_result["fan_recommendation"],
        "recommendations": rec_result["messages"],
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(LATEST_PREDICTION_JSON, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)

    if init_firebase() and db is not None:
        db.reference(FIREBASE_PREDICTION_PATH).set(payload)
        print(f"[FIREBASE OK] Prediksi untuk {payload['forecast_time']} berhasil ditulis.")
    else:
        print("[LOCAL OK] Prediksi selesai (mode offline, disimpan di models/latest_prediction.json):")
        print(json.dumps(payload, indent=2, ensure_ascii=False))

    return payload


if __name__ == "__main__":
    run_hourly_prediction()
