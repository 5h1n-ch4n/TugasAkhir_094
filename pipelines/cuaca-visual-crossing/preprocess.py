"""
Praproses data AWS_TPST_VC: bersihkan, agregasi per jam, bangun fitur, susun
dataset supervisi X(t) -> y(t+1).

Perbedaan terhadap pipeline `aws-svm-pejantan` (data simulasi):
  * Label kelas cuaca memakai ground-truth `conditions` dari Visual Crossing
    (lihat `config.label_from_conditions`), bukan ambang sintetis.
  * Data sumber sudah per jam, sehingga tidak ada tahap resample agresif.
  * Data diambil dari Firebase bila tersedia, dengan fallback ke
    `data/raw_history.csv` hasil konversi Visual Crossing.

Jalankan:
    python preprocess.py
"""

from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

try:
    import firebase_admin
    from firebase_admin import credentials, db

    HAS_FIREBASE = True
except ImportError:  # pragma: no cover - dependensi opsional
    firebase_admin = None
    credentials = None
    db = None
    HAS_FIREBASE = False

from config import (
    DATASET_CSV,
    FEATURE_COLS,
    FIREBASE_HISTORY_PATH,
    PHYSICAL_LIMITS,
    RAW_HISTORY_CSV,
    REGRESSION_TARGETS,
    label_from_conditions,
    label_from_features,
)


def init_firebase() -> bool:
    """Inisialisasi Firebase Admin SDK dari GitHub Secrets atau file lokal."""
    if not HAS_FIREBASE:
        return False

    if firebase_admin._apps:
        return True

    db_url = os.environ.get("FIREBASE_DB_URL")
    cred_json = os.environ.get("FIREBASE_CREDENTIALS")

    if not db_url:
        return False

    if cred_json:
        cred_dict = json.loads(cred_json)
        cred = credentials.Certificate(cred_dict)
    elif os.path.exists("serviceAccountKey.json"):
        cred = credentials.Certificate("serviceAccountKey.json")
    else:
        return False

    firebase_admin.initialize_app(cred, {"databaseURL": db_url})
    return True


def _records_from_firebase(limit: int) -> pd.DataFrame:
    """Baca riwayat dari Firebase dan ubah menjadi DataFrame datar."""
    ref = db.reference(FIREBASE_HISTORY_PATH)
    raw_dict = ref.order_by_key().limit_to_last(limit).get()
    if not raw_dict:
        return pd.DataFrame()

    records = []
    for key, val in raw_dict.items():
        if not isinstance(val, dict):
            continue
        cuaca = val.get("cuaca", val)
        records.append(
            {
                "timestamp": val.get("timestamp", key),
                "suhu": cuaca.get("suhu", cuaca.get("suhu_c")),
                "kelembapan": cuaca.get("kelembapan", cuaca.get("kelembapan_persen")),
                "tekanan": cuaca.get("tekanan", cuaca.get("tekanan_hpa")),
                "cahaya": cuaca.get("cahaya", cuaca.get("cahaya_lux")),
                "hujan": cuaca.get("hujan", cuaca.get("hujan_interval_mm", 0.0)),
                "kecepatan_angin": cuaca.get(
                    "kecepatan_angin", cuaca.get("angin_kmh", 0.0)
                ),
                "cloudcover": val.get("cloudcover", val.get("cloudcover_persen", 0.0)),
                "kondisi_cuaca": val.get("kondisi_cuaca", val.get("conditions", "")),
            }
        )
    return pd.DataFrame(records)


def fetch_raw_data(limit: int = 50000) -> pd.DataFrame:
    """Ambil data dari Firebase Realtime Database atau fallback ke CSV lokal."""
    if init_firebase():
        df = _records_from_firebase(limit)
        if not df.empty:
            print(f"[INFO] Mengambil {len(df)} rekaman dari Firebase.")
            return df
        print("[WARN] Node Firebase kosong, memakai CSV lokal.")

    if os.path.exists(RAW_HISTORY_CSV):
        print(f"[INFO] Membaca dataset lokal dari {RAW_HISTORY_CSV}.")
        return pd.read_csv(RAW_HISTORY_CSV)

    raise FileNotFoundError(
        "Data Firebase kosong dan file data/raw_history.csv tidak ditemukan. "
        "Jalankan 'python convert_visual_crossing.py' terlebih dahulu."
    )


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validasi numerik, zona waktu WIB, deduplikasi, dan filtering outlier fisis."""
    df = df.copy()

    ts_num = pd.to_numeric(df["timestamp"], errors="coerce")
    if ts_num.notna().sum() > 0:
        unit = "ms" if ts_num.median() > 1e11 else "s"
        df["datetime"] = pd.to_datetime(ts_num, unit=unit, utc=True).dt.tz_convert(
            "Asia/Jakarta"
        )
    else:
        df["datetime"] = pd.to_datetime(df["timestamp"], errors="coerce").dt.tz_localize(
            "Asia/Jakarta", ambiguous="NaT", nonexistent="NaT"
        )

    df = df.dropna(subset=["datetime"]).sort_values("datetime")
    df = df.drop_duplicates(subset=["datetime"], keep="last")

    # `cloudcover` wajib ada sebagai fitur klasifikasi. Bila sumber data
    # tidak menyediakannya (misalnya rekaman lama di Firebase), isi dengan 0
    # agar proses tetap berjalan.
    if "cloudcover" not in df.columns:
        df["cloudcover"] = 0.0
    df["cloudcover"] = pd.to_numeric(df["cloudcover"], errors="coerce").fillna(0.0)

    if "kondisi_cuaca" not in df.columns:
        df["kondisi_cuaca"] = ""

    for col, (low, high) in PHYSICAL_LIMITS.items():
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df[df[col].between(low, high)]

    return df.set_index("datetime")


def build_hourly_features(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Agregasi per jam dan pembentukan 12 fitur kausal."""
    hourly = df_clean.resample("1h").agg(
        {
            "suhu": "mean",
            "kelembapan": "mean",
            "tekanan": "mean",
            "cahaya": "max",
            "hujan": "sum",
            "kecepatan_angin": "mean",
            "cloudcover": "mean",
        }
    )

    # Keadaan cuaca diambil dari rekaman terakhir pada jam tersebut.
    if "kondisi_cuaca" in df_clean.columns:
        conditions = (
            df_clean["kondisi_cuaca"]
            .astype(str)
            .groupby(pd.Grouper(freq="1h"))
            .last()
        )
        hourly["kondisi_cuaca"] = conditions.reindex(hourly.index).ffill()

    hourly = hourly.dropna(subset=["suhu", "kelembapan"]).copy()

    hourly["temp_change_1h"] = hourly["suhu"].diff(1)
    hourly["humidity_change_1h"] = hourly["kelembapan"].diff(1)
    hourly["pressure_change_1h"] = hourly["tekanan"].diff(1)

    hourly["rain_sum_3h"] = hourly["hujan"].rolling(window=3, min_periods=1).sum()
    hourly["temp_avg_3h"] = hourly["suhu"].rolling(window=3, min_periods=1).mean()
    hourly["humidity_avg_3h"] = hourly["kelembapan"].rolling(window=3, min_periods=1).mean()

    hourly = hourly.dropna(subset=FEATURE_COLS).copy()

    # Pelabelan: pakai ground-truth Visual Crossing bila tersedia.
    if "kondisi_cuaca" in hourly.columns:
        hourly["weather_class"] = [
            label_from_conditions(str(cond or ""), float(hujan))
            for cond, hujan in zip(hourly["kondisi_cuaca"], hourly["hujan"])
        ]
    else:
        hourly["weather_class"] = [
            label_from_features(hujan, lembap, cahaya)
            for hujan, lembap, cahaya in zip(
                hourly["hujan"], hourly["kelembapan"], hourly["cahaya"]
            )
        ]

    return hourly


def build_supervised_dataset(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Susun pasangan X(t) -> y(t+1) dengan verifikasi selisih waktu tepat 1 jam."""
    df = hourly_df.reset_index().copy()

    df["target_datetime"] = df["datetime"].shift(-1)
    df["target_class"] = df["weather_class"].shift(-1)
    for col in REGRESSION_TARGETS:
        df[f"target_{col}"] = df[col].shift(-1)

    delta_hours = (df["target_datetime"] - df["datetime"]).dt.total_seconds() / 3600.0
    valid_mask = delta_hours.between(0.95, 1.05)

    supervised = df[valid_mask].dropna().reset_index(drop=True)
    return supervised


def main() -> None:
    raw_df = fetch_raw_data()
    clean_df = clean_dataframe(raw_df)
    hourly_df = build_hourly_features(clean_df)
    supervised_df = build_supervised_dataset(hourly_df)

    os.makedirs(os.path.dirname(DATASET_CSV), exist_ok=True)
    supervised_df.to_csv(DATASET_CSV, index=False)

    print(f"[OK] Dataset bersih siap latih: {len(supervised_df)} sampel per jam -> {DATASET_CSV}")
    print("[INFO] Distribusi kelas pada seluruh dataset:")
    print(supervised_df["target_class"].value_counts().to_string())


if __name__ == "__main__":
    main()
