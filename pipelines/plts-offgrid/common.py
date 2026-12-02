"""Konstanta bersama pipeline PLTS off-grid (selaras dokumen perancangan)."""

from __future__ import annotations

RECORD_INTERVAL_S = 10
WINDOW_RECORDS = 6

FEATURE_COLS = [
    "V", "I", "P",
    "V_mean_w", "I_mean_w", "P_mean_w",
    "P_std_w",
    "dV", "dI", "dP",
    "hour_sin", "hour_cos",
]

CLASS_LABELS = {
    0: "MALAM",
    1: "NORMAL",
    2: "IRADIASI_RENDAH",
    3: "PENURUNAN_DAYA",
    4: "CHARGING_DIBATASI",
    5: "GANGGUAN",
}

CLASS_ALARM = {0: False, 1: False, 2: False, 3: True, 4: False, 5: True}

ALARM_LEVEL = {3: "warning", 5: "danger"}
