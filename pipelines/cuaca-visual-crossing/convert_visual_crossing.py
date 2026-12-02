"""
Konversi data mentah Visual Crossing -> skema AWS per jam.

Sumber data: Visual Crossing Weather API (history), titik koordinat
-7.048 / 110.435 (TPST Universitas Diponegoro, Semarang). Berkas CSV yang
dihasilkan Visual Crossing memakai satuan imperial (Fahrenheit, inci, mil/jam)
sehingga WAJIB dikonversi ke satuan yang dipakai pipeline (Celsius, mm, km/jam).

Berkas hasil: data/raw_history.csv dengan kolom:
    timestamp, datetime, suhu, kelembapan, tekanan, cahaya, hujan,
    kecepatan_angin, kondisi_cuaca, lat, lon

Kolom `kondisi_cuaca` menyimpan ground-truth `conditions` dari Visual Crossing
yang dipakai sebagai label kelas cuaca pada tahap pelabelan.

Jalankan:
    python convert_visual_crossing.py
"""

from __future__ import annotations

import glob
import os

import pandas as pd

from config import (
    F_TO_C,
    HUJAN_LEBAT_MM,
    INCH_TO_MM,
    MPH_TO_KMH,
    RAW_HISTORY_CSV,
    STATION_LAT,
    STATION_LON,
    VISUAL_CROSSING_DIR,
    W_M2_TO_LUX,
)

#: Nama berkas CSV Visual Crossing yang diproses (urutan kronologis).
CSV_FILES = [
    "14aug_14sep.csv",
    "15sep_15oct.csv",
    "16oct_14nov.csv",
]


def find_csv_files(directory=None) -> list:
    """Kumpulkan seluruh CSV Visual Crossing di dalam folder data."""
    directory = directory or VISUAL_CROSSING_DIR
    if not os.path.isdir(directory):
        return []
    return sorted(glob.glob(os.path.join(directory, "*.csv")))


def load_visual_crossing(directory=None) -> pd.DataFrame:
    """Baca dan gabungkan seluruh CSV Visual Crossing menjadi satu DataFrame."""
    paths = find_csv_files(directory)
    if not paths:
        raise FileNotFoundError(
            f"Tidak ada berkas CSV Visual Crossing di '{directory}'. "
            "Letakkan berkas hasil unduhan Visual Crossing di folder tersebut."
        )

    frames = []
    for path in paths:
        frame = pd.read_csv(path)
        frame["_source_file"] = os.path.basename(path)
        frames.append(frame)
        print(f"[INFO] Dibaca {os.path.basename(path)}: {len(frame)} baris")

    combined = pd.concat(frames, ignore_index=True)
    print(f"[INFO] Total gabungan: {len(combined)} baris dari {len(paths)} berkas")
    return combined


def convert_to_aws_schema(raw: pd.DataFrame) -> pd.DataFrame:
    """Konversi satuan imperial Visual Crossing ke satuan AWS (Celsius, mm, km/jam)."""
    df = raw.copy()

    # --- Waktu -------------------------------------------------------------
    # Visual Crossing memakai ISO-8601 tanpa zona waktu: waktu lokal lokasi
    # stasiun. Toolkit lokal gerandoateway memakai WIB (UTC+7) untuk seluruh
    # aplikasi, sehingga timestamp dinormalisasi ke WIB.
    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df = df.dropna(subset=["datetime"])

    # Buang kolom name/stations yang berisi koordinat dengan koma (duplikat).
    df["lat_parsed"] = pd.to_numeric(
        df["name"].astype(str).str.split(",").str[0].str.strip(), errors="coerce"
    )
    df["lon_parsed"] = pd.to_numeric(
        df["name"].astype(str).str.split(",").str[1].str.strip(), errors="coerce"
    )
    lat = df["lat_parsed"].dropna().median()
    lon = df["lon_parsed"].dropna().median()

    # --- Suhu: Fahrenheit -> Celsius --------------------------------------
    df["suhu"] = (pd.to_numeric(df["temp"], errors="coerce") - 32.0) * F_TO_C

    # --- Kelembapan: sudah persen ----------------------------------------
    df["kelembapan"] = pd.to_numeric(df["humidity"], errors="coerce")

    # --- Tekanan: sudah hPa ----------------------------------------------
    df["tekanan"] = pd.to_numeric(df["sealevelpressure"], errors="coerce")

    # --- Cahaya: W/m^2 -> lux ---------------------------------------------
    df["cahaya"] = pd.to_numeric(df["solarradiation"], errors="coerce") * W_M2_TO_LUX

    # --- Curah hujan: inci -> mm -----------------------------------------
    df["hujan"] = pd.to_numeric(df["precip"], errors="coerce") * INCH_TO_MM

    # --- Tutupan awan: persen, dipakai sebagai fitur klasifikasi ---------
    df["cloudcover"] = pd.to_numeric(df["cloudcover"], errors="coerce")

    # --- Kecepatan angin: mil/jam -> km/jam -----------------------------
    df["kecepatan_angin"] = pd.to_numeric(df["windspeed"], errors="coerce") * MPH_TO_KMH

    # --- Ground-truth kondisi cuaca --------------------------------------
    df["kondisi_cuaca"] = df["conditions"].astype(str).str.strip()

    # --- Rakit keluaran ---------------------------------------------------
    out = pd.DataFrame(
        {
            "datetime": df["datetime"],
            "suhu": df["suhu"].round(2),
            "kelembapan": df["kelembapan"].round(2),
            "tekanan": df["tekanan"].round(2),
            "cahaya": df["cahaya"].round(1),
            "hujan": df["hujan"].round(4),
            "kecepatan_angin": df["kecepatan_angin"].round(2),
            "cloudcover": df["cloudcover"].round(1),
            "kondisi_cuaca": df["kondisi_cuaca"],
            "lat": round(float(lat), 6),
            "lon": round(float(lon), 6),
        }
    )

    # Buang baris duplikat (Tgz jam yang sama muncul di dua berkas bila
    # rentang unduhan saling tumpang tindih).
    out = out.sort_values("datetime").drop_duplicates(subset=["datetime"], keep="last")
    out = out.reset_index(drop=True)

    # Deteksi jam yang hilang agar celah data terlihat jelas di log.
    full = pd.date_range(out["datetime"].min(), out["datetime"].max(), freq="h")
    missing = sorted(set(full) - set(out["datetime"]))
    if missing:
        print(f"[WARN] {len(missing)} jam hilang dari rentang unduhan (data gap).")
    else:
        print("[OK] Rentang waktu lengkap, tidak ada jam yang hilang.")

    return out


def to_epoch_millis(df: pd.DataFrame) -> pd.DataFrame:
    """Tambahkan kolom `timestamp` epoch milisi dari kolom `datetime` (WIB)."""
    out = df.copy()
    localized = out["datetime"].dt.tz_localize("Asia/Jakarta", ambiguous="NaT", nonexistent="NaT")
    out["timestamp"] = (localized.astype("int64") // 10**6).astype("int64")
    # Kolom datetime tetap disimpan sebagai teks ISO agar mudah dibaca manusia.
    out["datetime"] = out["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out


def main() -> None:
    raw = load_visual_crossing()
    converted = convert_to_aws_schema(raw)
    final = to_epoch_millis(converted)

    os.makedirs(os.path.dirname(RAW_HISTORY_CSV), exist_ok=True)
    final.to_csv(RAW_HISTORY_CSV, index=False)

    print(f"[OK] Data mentah real ditulis ke {RAW_HISTORY_CSV}")
    print(f"     Baris      : {len(final)}")
    print(f"     Rentang    : {final['datetime'].iloc[0]} s/d {final['datetime'].iloc[-1]}")
    print(f"     Suhu       : {final['suhu'].min():.1f} .. {final['suhu'].max():.1f} °C")
    print(f"     Hujan total: {final['hujan'].sum():.1f} mm")
    print(f"     Lokasi     : {STATION_LAT}, {STATION_LON}")
    print(f"     Ambang hujan lebat: {HUJAN_LEBAT_MM} mm/jam")


if __name__ == "__main__":
    main()
