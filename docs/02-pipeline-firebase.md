# Pipeline: olah data → Firebase → prediksi

## Struktur

- `pipelines/cuaca-simulasi/` — data simulasi, stasiun `AWS_TPST_01`
- `pipelines/cuaca-visual-crossing/` — data riil Visual Crossing (`AWS_TPST_VC`)
- `pipelines/plts-offgrid/` — klasifikasi operasi PLTS (INA226)

## Environment (sama dengan referensi)

```powershell
$env:FIREBASE_DB_URL = "https://kandang-ayam-svm-default-rtdb.asia-southeast1.firebasedatabase.app/"
# Opsional Admin SDK:
$env:FIREBASE_CREDENTIALS_PATH = "..\pipelines\cuaca-visual-crossing\serviceAccountKey.json"
```

Service account disalin dari referensi ke `pipelines/cuaca-visual-crossing/serviceAccountKey.json` (jangan di-commit publik).

## Urutan cuaca simulasi

Dari `pipelines/cuaca-simulasi` dengan Python venv dashboard:

```powershell
cd "..\dashboard"
.\.venv\Scripts\python.exe ..\pipelines\cuaca-simulasi\generate_data.py
cd ..\pipelines\cuaca-simulasi
..\dashboard\.venv\Scripts\python.exe preprocess.py
..\dashboard\.venv\Scripts\python.exe train_svm.py
..\dashboard\.venv\Scripts\python.exe predict.py
..\dashboard\.venv\Scripts\python.exe upload_to_firebase.py
```

`upload_to_firebase.py` menulis batch ke `aws_data/AWS_TPST_01/history`. ESP32 tetap menulis ke `AWS_Monitoring/*` secara paralel.

## Menghubungkan data ESP32 ke pipeline SVM

Setelah ESP32 stabil, jalankan `preprocess.py` dengan sumber riwayat dari Firebase atau ekspor CSV dari SD, lalu ulangi `train_svm` / `predict`. Untuk tugas akhir fase simulasi, cukup jalankan alur di atas.

## PLTS

```powershell
cd pipelines\plts-offgrid
..\dashboard\.venv\Scripts\python.exe generate_data.py
..\dashboard\.venv\Scripts\python.exe preprocess.py
..\dashboard\.venv\Scripts\python.exe train_svm.py
..\dashboard\.venv\Scripts\python.exe predict.py
```

Hasil: `models/plts_latest_prediction.json` dibaca menu Monitoring PLTS.

## Skema node Firebase (ringkas)

| Path | Penulis | Dipakai untuk |
|------|---------|----------------|
| `AWS_Monitoring/terkini` | ESP32 | Cuaca & daya realtime di dashboard |
| `AWS_Monitoring/riwayat/*` | ESP32 | Arsip per menit dari modul AWS |
| `aws_data/{station_id}/history` | Pipeline Python | Riwayat olahan / simulasi |
| `predictions/{station_id}` | Pipeline `predict.py` | Prediksi SVM di menu Prediksi |

ESP32 dan pipeline dapat berjalan bersamaan; dashboard membaca keduanya dengan prioritas yang dijelaskan di `dashboard/firebase_client.py`.
