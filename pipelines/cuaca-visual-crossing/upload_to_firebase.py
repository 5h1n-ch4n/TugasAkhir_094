"""
Unggah data mentah Visual Crossing ke Firebase Realtime Database.

Node tujuan: `aws_data/AWS_TPST_VC/history` (TERPISAH dari data simulasi
`AWS_TPST_01` supaya keduanya bisa dibandingkan berdampingan di aplikasi).

Format tiap rekaman mengikuti skema yang sudah dipahami aplikasi Streamlit:

    sim_<timestamp_ms>: {
        "timestamp": 1786000000000,
        "kondisi_cuaca": "Partially cloudy",
        "cuaca": {
            "suhu_c": 27.31,
            "kelembapan_persen": 78.20,
            "tekanan_hpa": 1011.00,
            "cahaya_lux": 45210.0,
            "hujan_interval_mm": 0.0,
            "angin_kmh": 4.83
        },
        "lokasi": { "lat": -7.048, "lon": 110.435 }
    }

Jalankan:
    python upload_to_firebase.py
"""

from __future__ import annotations

import json
import os
import sys

import pandas as pd

try:
    import firebase_admin
    from firebase_admin import credentials, db
except ImportError:  # pragma: no cover - dependensi opsional
    print("[ERROR] firebase-admin belum terpasang. Jalankan: pip install firebase-admin")
    sys.exit(1)

from config import (
    FIREBASE_HISTORY_PATH,
    RAW_HISTORY_CSV,
    STATION_ID,
)

CRED_FILE = "serviceAccountKey.json"


def get_database_url() -> str:
    """Ambil URL database dari environment variable atau interaktif."""
    db_url = os.environ.get("FIREBASE_DB_URL")
    if not db_url:
        print("FIREBASE_DB_URL belum diset.")
        db_url = input("Masukkan FIREBASE_DB_URL Anda: ").strip()
    if not db_url:
        print("[ERROR] FIREBASE_DB_URL wajib diisi.")
        sys.exit(1)
    return db_url


def build_payload(df: pd.DataFrame) -> dict:
    """Ubah DataFrame AWS menjadi payload JSON untuk Realtime Database."""
    payload = {}
    for _, row in df.iterrows():
        ts = int(row["timestamp"])
        record = {
            "timestamp": ts,
            "kondisi_cuaca": str(row.get("kondisi_cuaca", "") or ""),
            "cloudcover": round(float(row.get("cloudcover", 0.0) or 0.0), 1),
            "cuaca": {
                "suhu_c": round(float(row["suhu"]), 2),
                "kelembapan_persen": round(float(row["kelembapan"]), 2),
                "tekanan_hpa": round(float(row["tekanan"]), 2),
                "cahaya_lux": round(float(row["cahaya"]), 1),
                "hujan_interval_mm": round(float(row["hujan"]), 4),
                "angin_kmh": round(float(row["kecepatan_angin"]), 2),
            },
        }
        if pd.notna(row.get("lat")) and pd.notna(row.get("lon")):
            record["lokasi"] = {
                "lat": round(float(row["lat"]), 6),
                "lon": round(float(row["lon"]), 6),
            }
        payload[f"sim_{ts}"] = record
    return payload


def main() -> None:
    db_url = get_database_url()

    if not os.path.exists(CRED_FILE):
        print(f"[ERROR] File '{CRED_FILE}' tidak ditemukan di folder proyek.")
        print("        Unduh service account dari Firebase Console > Project Settings.")
        sys.exit(1)

    if not os.path.exists(RAW_HISTORY_CSV):
        print(f"[ERROR] File '{RAW_HISTORY_CSV}' belum ada.")
        print("        Jalankan 'python convert_visual_crossing.py' lebih dahulu.")
        sys.exit(1)

    if not firebase_admin._apps:
        cred = credentials.Certificate(CRED_FILE)
        firebase_admin.initialize_app(cred, {"databaseURL": db_url})

    df = pd.read_csv(RAW_HISTORY_CSV)
    payload = build_payload(df)

    print(f"[INFO] Mengunggah {len(payload)} rekaman ke '{FIREBASE_HISTORY_PATH}'...")
    db.reference(FIREBASE_HISTORY_PATH).set(payload)

    print(
        f"[OK] Data real Visual Crossing untuk {STATION_ID} berhasil masuk ke "
        "Firebase Realtime Database!"
    )


if __name__ == "__main__":
    main()
