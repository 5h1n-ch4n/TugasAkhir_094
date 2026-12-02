"""Hitung 12 fitur dari jendela 6 record (60 detik)."""

from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from common import FEATURE_COLS, WINDOW_RECORDS


def cyclic_hour(timestamp: pd.Timestamp) -> tuple[float, float]:
    if timestamp.tzinfo is None:
        ts = timestamp.tz_localize("Asia/Jakarta")
    else:
        ts = timestamp.tz_convert("Asia/Jakarta")
    hour = ts.hour + ts.minute / 60.0 + ts.second / 3600.0
    angle = 2.0 * math.pi * hour / 24.0
    return math.sin(angle), math.cos(angle)


def compute_features_from_window(window: pd.DataFrame) -> Optional[Dict[str, float]]:
    """Bangun vektor fitur dari tepat WINDOW_RECORDS baris berurutan."""
    if len(window) < WINDOW_RECORDS:
        return None
    w = window.tail(WINDOW_RECORDS).copy()
    latest = w.iloc[-1]
    prev = w.iloc[-2]

    hour_sin, hour_cos = cyclic_hour(pd.to_datetime(latest["timestamp"], utc=True))

    feats = {
        "V": float(latest["V"]),
        "I": float(latest["I"]),
        "P": float(latest["P"]),
        "V_mean_w": float(w["V"].mean()),
        "I_mean_w": float(w["I"].mean()),
        "P_mean_w": float(w["P"].mean()),
        "P_std_w": float(w["P"].std(ddof=0)),
        "dV": float(latest["V"] - prev["V"]),
        "dI": float(latest["I"] - prev["I"]),
        "dP": float(latest["P"] - prev["P"]),
        "hour_sin": hour_sin,
        "hour_cos": hour_cos,
    }
    for key in FEATURE_COLS:
        feats.setdefault(key, 0.0)
    return feats


def build_feature_rows(records: pd.DataFrame) -> pd.DataFrame:
    """Ubah record mentah menjadi dataset berfitur (tanpa warm-up tiap segmen)."""
    records = records.sort_values("timestamp").reset_index(drop=True)
    rows: List[Dict[str, float]] = []
    for end_idx in range(WINDOW_RECORDS - 1, len(records)):
        seg = records.iloc[end_idx - WINDOW_RECORDS + 1 : end_idx + 1]
        if seg["valid"].min() < 1:
            continue
        gap = seg["timestamp"].diff().dt.total_seconds().dropna()
        if (gap > 15).any():
            continue
        feats = compute_features_from_window(seg)
        if feats is None:
            continue
        feats["timestamp"] = seg.iloc[-1]["timestamp"]
        if "label" in seg.columns:
            feats["label"] = int(seg.iloc[-1]["label"])
        rows.append(feats)
    return pd.DataFrame(rows)
