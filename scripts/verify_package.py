#!/usr/bin/env python3
"""Verifikasi kelengkapan paket Tugas Akhir (PLS FINAL)."""
from __future__ import annotations

import compileall
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERRORS: list[str] = []

def need(path: str) -> None:
    if not (ROOT / path).exists():
        ERRORS.append(f"File hilang: {path}")

def check_ino(rel: str) -> None:
    text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
    defs = len(re.findall(r"^const unsigned long SEND_INTERVAL_MS", text, re.M))
    if defs != 1:
        ERRORS.append(f"{rel}: harus 1 definisi SEND_INTERVAL_MS, ketemu {defs}")
    if "60000" not in text:
        ERRORS.append(f"{rel}: interval 60000 tidak ditemukan")

# wajib ada
for p in [
    "README.md",
    "docs/00-ikhtisar.md",
    "docs/01-firmware-esp32.md",
    "docs/02-pipeline-firebase.md",
    "docs/03-dashboard-streamlit.md",
    "docs/04-mode-sementara.md",
    "dashboard/app.py",
    "dashboard/ui_components.py",
    "firmware/esp32-aws/ambil_DataESP32_UNDIP/ambil_DataESP32_UNDIP.ino",
    "firmware/esp32-aws/ambil_DataESP32_Hotspot/ambil_DataESP32_Hotspot.ino",
    "pipelines/cuaca-simulasi/models/latest_prediction.json",
    "pipelines/cuaca-visual-crossing/serviceAccountKey.json",
    "pipelines/plts-offgrid/models/plts_latest_prediction.json",
]:
    need(p)

check_ino("firmware/esp32-aws/ambil_DataESP32_UNDIP/ambil_DataESP32_UNDIP.ino")
check_ino("firmware/esp32-aws/ambil_DataESP32_Hotspot/ambil_DataESP32_Hotspot.ino")

if not compileall.compile_dir(ROOT / "dashboard", quiet=1):
    ERRORS.append("compileall dashboard gagal")

if ERRORS:
    print("VERIFIKASI GAGAL:")
    for e in ERRORS:
        print(" -", e)
    sys.exit(1)

print("VERIFIKASI OK — paket lengkap dan modul dashboard valid.")
