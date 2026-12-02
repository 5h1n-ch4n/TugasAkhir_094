# Pengujian — Monitoring Kandang & SVM

Folder ini berisi pengujian otomatis untuk:

1. **Model SVM** (`svm/`) — metode yang selaras dengan pipeline latih (`train_svm.py`):
   - Pembagian data **temporal** 80/20 (bukan acak) untuk cuaca.
   - **StratifiedKFold** + **GridSearchCV** (skor `f1_weighted`) pada SVC.
   - **SVR** per target regresi; metrik **MAE** dan **RMSE** pada hold-out.
   - Pipeline **PLTS**: **GroupKFold** per hari + GridSearchCV (`f1_macro`).

2. **Aplikasi blackbox** (`blackbox/`) — input/keluaran tanpa mengandalkan detail implementasi internal:
   - Autentikasi lokal (`AuthService`).
   - Perhitungan domain THI & stres panas (`data_service`).
   - Normalisasi payload prediksi & ketersediaan model.
   - Smoke test: impor modul dashboard & kompilasi.

## Menjalankan

Dari root proyek **Tugas Akhir (PLS FINAL)**:

```powershell
cd dashboard
pip install -r requirements.txt
cd ..
python -m pytest testing -v
```

### Hanya SVM atau hanya blackbox

```powershell
python -m pytest testing/svm -v
python -m pytest testing/blackbox -v
```

### Pengujian lambat (latih ulang penuh pada data simulasi)

```powershell
python -m pytest testing/svm -v -m slow
```

## Struktur

```
testing/
  conftest.py          # path proyek & fixture bersama
  fixtures/            # data uji kecil (opsional)
  svm/
    test_cuaca_svm.py
    test_plts_svm.py
    test_model_artifacts.py
  blackbox/
    test_auth.py
    test_data_service.py
    test_app_smoke.py
```

## Dokumentasi uji manual (blackbox UI)

| ID | Skenario | Input | Ekspektasi |
|----|-----------|-------|------------|
| BB-01 | Login lokal gagal | email/kata sandi salah | Pesan galat, `auth_ok` tetap false |
| BB-02 | Login lokal sukses | akun terdaftar valid | Masuk ke menu Dashboard |
| BB-03 | THI nyaman | suhu 28°C, RH 65% | Status NYAMAN, kipas normal |
| BB-04 | THI bahaya | suhu 32°C, RH 80% | Status BAHAYA, kipas 100% |
| BB-05 | Prediksi lokal | buka halaman Prediksi Cuaca | Kartu kelas cuaca & probabilitas terisi bila `models/` ada |

Jalankan UI: `streamlit run dashboard/app.py` dari root proyek.
