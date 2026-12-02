"""Inferensi kondisi operasional PLTS dari record terbaru."""

from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import joblib
import pandas as pd

from common import CLASS_ALARM, CLASS_LABELS, FEATURE_COLS
from config import LATEST_PREDICTION_JSON, MODEL_META_JSON, SVM_CLASSIFIER_PKL
from features import build_feature_rows
from preprocess import load_records

WIB = ZoneInfo("Asia/Jakarta")


def run_prediction() -> dict:
    model = joblib.load(SVM_CLASSIFIER_PKL)
    records = load_records()
    feat_df = build_feature_rows(records)
    if feat_df.empty:
        raise RuntimeError("Fitur belum cukup (butuh minimal 6 record valid berurutan).")

    latest = feat_df.iloc[[-1]]
    X = latest[FEATURE_COLS]
    pred_code = int(model.predict(X)[0])
    proba = model.predict_proba(X)[0]
    classes = model.classes_
    probs = {CLASS_LABELS.get(int(c), str(c)): round(float(p) * 100.0, 2) for c, p in zip(classes, proba)}

    ts = pd.to_datetime(latest.iloc[0]["timestamp"], utc=True).tz_convert(WIB)
    payload = {
        "timestamp_wib": ts.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "predicted_code": pred_code,
        "predicted_class": CLASS_LABELS.get(pred_code, "UNKNOWN"),
        "alarm": CLASS_ALARM.get(pred_code, False),
        "probabilities_pct": probs,
        "telemetry": {
            "V": round(float(latest.iloc[0]["V"]), 3),
            "I": round(float(latest.iloc[0]["I"]), 3),
            "P": round(float(latest.iloc[0]["P"]), 3),
            "P_mean_w": round(float(latest.iloc[0]["P_mean_w"]), 3),
            "P_std_w": round(float(latest.iloc[0]["P_std_w"]), 4),
        },
        "disclaimer": "Hasil dari data simulasi / pipeline demo — ganti dengan data ukur Anda.",
    }

    LATEST_PREDICTION_JSON.parent.mkdir(parents=True, exist_ok=True)
    with LATEST_PREDICTION_JSON.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return payload


if __name__ == "__main__":
    run_prediction()
