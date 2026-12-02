# Kandang Monitor — Dashboard Streamlit

Aplikasi web monitoring AWS kandang ayam pejantan, prediksi SVM, dan PLTS off-grid.

## Menjalankan (Windows)

```powershell
cd "dashboard"
.\setup_windows.ps1
streamlit run app.py
```

Atau double-click `jalankan.bat`.

Buka http://localhost:8501

## Kredensial

| File | Fungsi |
|------|--------|
| `.streamlit/secrets.toml` | URL DB, API key, path service account |
| `../pipelines/cuaca-visual-crossing/serviceAccountKey.json` | Admin SDK (baca riwayat Firebase) |

## Menu aplikasi

- **Dashboard** — data realtime ESP32, THI, prediksi, grafik
- **Prediksi Cuaca** — kelas cuaca & regresi jam berikutnya
- **Monitoring PLTS** — status operasi surya
- **Riwayat Data** — tren historis per stasiun
- **Manajemen Lokasi** — metadata stasiun AWS
- **Profil** — nama tampilan & foto

## Status AWS Error

Stasiun `AWS_TPST_01` / `AWS_TPST_02` menampilkan **AWS Error** bila node `AWS_Monitoring/terkini` belum ada. Gunakan stasiun `AWS_TPST_VC` untuk demo data Visual Crossing.

Tutorial lengkap: [../docs/03-dashboard-streamlit.md](../docs/03-dashboard-streamlit.md)  
Mode alat belum jadi: [../docs/04-mode-sementara.md](../docs/04-mode-sementara.md)
