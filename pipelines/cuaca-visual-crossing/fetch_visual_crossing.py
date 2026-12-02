"""
Unduh data cuaca Visual Crossing (history) untuk stasiun AWS_TPST_VC.

Skrip ini Opsional. Pipeline utama berjalan pada data CSV yang sudah diunduh
secara manual. Gunakan skrip ini bila ingin menambah rentang data baru
(misalnya monitoring berlanjut setelah 14 Nov 2026).

Visual Crossing menyediakan riwayat cuaca hingga 15 hari ke belakang
(riwayat masa lalu tidak boleh lebih dari 15 hari dari hari unduhan).

Cara pakai:
    1. Isi environment variable API key:
         set VC_API_KEY=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx   (Windows CMD)
         export VC_API_KEY=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx (Linux/macOS)
    2. Jalankan:
         python fetch_visual_crossing.py
    3. Hasil unduhan disimpan ke data/visual_crossing/ lalu jalankan:
         python convert_visual_crossing.py
         python preprocess.py
         python train_svm.py
         python predict.py
         python upload_to_firebase.py
"""

from __future__ import annotations

import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from config import STATION_LAT, STATION_LON, VISUAL_CROSSING_DIR

#: Berapa hari ke belakang data yang diambil dalam satu unduhan.
HISTORY_DAYS = 14

#: Semua kolom yang dipakai pipeline beserta tipe aslinya di Visual Crossing.
ELEMENTS = (
    "datetime,temp,feelslike,dew,humidity,precip,precipprob,preciptype,"
    "snow,snowdepth,windgust,windspeed,winddir,sealevelpressure,cloudcover,"
    "visibility,solarradiation,solarenergy,uvindex,severerisk,conditions,icon"
)


def build_url(api_key: str, start: datetime, end: datetime) -> str:
    """Susun URL endpoint history Visual Crossing."""
    params = {
        "key": api_key,
        "units": "imperial",
        "elements": ELEMENTS,
        "start": start.strftime("%Y-%m-%d"),
        "end": end.strftime("%Y-%m-%d"),
        "includestations": "false",
    }
    query = urllib.parse.urlencode(params)
    return (
        "https://weather.visualcrossing.com/weather/history/aggregate?"
        f"{query}&locations={STATION_LAT},{STATION_LON}"
    )


def download(api_key: str, start: datetime, end: datetime, output: Path) -> bool:
    """Unduh satu berkas CSV history dan simpan ke `output`."""
    url = build_url(api_key, start, end)
    print(f"[INFO] Mengunduh {start:%Y-%m-%d} s/d {end:%Y-%m-%d} ...")
    try:
        with urllib.request.urlopen(url, timeout=90) as response:
            body = response.read().decode("utf-8")
    except Exception as exc:  # pragma: no cover - jaringan
        print(f"[ERROR] Gagal mengunduh: {exc}")
        return False

    if body.lstrip().lower().startswith("<"):
        print("[ERROR] Server mengembalikan halaman HTML, bukan CSV.")
        print("        Periksa API key, masa berlaku langganan, dan rentang tanggal.")
        return False

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(body, encoding="utf-8")
    rows = len(body.strip().splitlines()) - 1
    print(f"[OK] Tersimpan {output} ({rows} baris)")
    return True


def main() -> None:
    api_key = os.environ.get("VC_API_KEY", "").strip()
    if not api_key:
        print("[ERROR] Environment variable VC_API_KEY belum diset.")
        print("        Contoh: set VC_API_KEY=your-key")
        sys.exit(1)

    end = datetime.now() - timedelta(days=1)
    start = end - timedelta(days=HISTORY_DAYS)
    stamp = f"{start:%d%b%Y}_{end:%d%b%Y}"
    output = Path(VISUAL_CROSSING_DIR) / f"{stamp}.csv"

    if not download(api_key, start, end, output):
        sys.exit(1)

    print()
    print("Langkah berikutnya:")
    print("  python convert_visual_crossing.py")
    print("  python preprocess.py")
    print("  python train_svm.py")
    print("  python predict.py")
    print("  python upload_to_firebase.py")


if __name__ == "__main__":
    main()
