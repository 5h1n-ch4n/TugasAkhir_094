# Dashboard Kandang Monitor (Streamlit)

## Instalasi

```powershell
cd "Tugas Akhir (PLS FINAL)\dashboard"
.\setup_windows.ps1
```

 atau manual:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
streamlit run app.py
```

## Secrets

File `dashboard/.streamlit/secrets.toml` sudah mengikuti referensi (`FIREBASE_DB_URL`, `FIREBASE_API_KEY`, `FIREBASE_PROJECT_ID`). Tambahkan `FIREBASE_CREDENTIALS_PATH` bila rules Firebase memerlukan Admin SDK.

## Menu

- **Dashboard** — realtime AWS (dari ESP), THI, prediksi SVM, grafik riwayat
- **Prediksi Cuaca** — detail kelas & regresi
- **Monitoring PLTS** — status surya off-grid
- **Riwayat Data** — tren historis
- **Manajemen Lokasi** — metadata stasiun
- **Profil** — foto & nama tampilan

## Tampilan AWS Error

Jika stasiun `AWS_TPST_01` / `AWS_TPST_02` belum menerima data ESP32, panel realtime menampilkan **AWS Error**. Prediksi, riwayat simulasi, dan Visual Crossing (`AWS_TPST_VC`) tidak terpengaruh.

## Desain UI

Tipografi Nunito Sans + Lora, palet straw/barn green/terracotta — disengaja menghindari pola UI generik (Inter, gradien ungu, kartu identik).
