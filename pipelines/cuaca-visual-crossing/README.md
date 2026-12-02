# AWS SVM Pejantan — Data Riil Visual Crossing

Pipeline *Machine Learning* berbasis **Support Vector Machine (SVC & SVR)** untuk
stasiun **AWS_TPST_VC**, memakai **data cuaca riil** dari Visual Crossing Weather
API (history) pada titik -7,048 / 110,435 (TPST Universitas Diponegoro,
Semarang), rentang **14 Agustus - 14 November 2026** (2.232 jam, tanpa celah).

Folder ini adalah **variasi data riil** dari pipeline `aws-svm-pejantan/`, yang
memakai data simulasi ESP32. Keduanya berjalan berdampingan dengan node
Firebase terpisah sehingga dapat dibandingkan.

---

## Aturan Domain Kandang Ayam Pejantan

Identik dengan pipeline simulasi (`config.py`):

1. **Tahan Suhu Dingin** — ayam pejantan toleran terhadap suhu dingin, sehingga
   sistem tidak memicu alarm pemanas (*brooding*).
2. **Prediksi Hujan Informatif** — klasifikasi hujan ditampilkan sebagai
   informasi cuaca lingkungan, bukan pemicu tindakan.
3. **Fokus Stres Panas (THI & Kontrol Kipas)** — risiko utama adalah *heat
   stress*. Saat `suhu >= 29,5 °C` atau `THI >= 78,0`, sistem merekomendasikan
   penyalaan kipas *exhaust/blower*.

---

## Perbedaan Utama vs Pipeline Simulasi

| Aspek | `aws-svm-pejantan/` | `aws-svm-pejantan-vc/` (ini) |
|---|---|---|
| Sumber data | Simulasi ESP32, 1 menit | **Visual Crossing riil, 1 jam** |
| Satuan sumber | SI (Celsius, mm) | **Imperial (Fahrenheit, inci, mil/jam)** |
| Label kelas | Ambang sintetis | **Ground-truth `conditions` Provider** |
| Jumlah fitur | 12 | **13 (tambahan `cloudcover`)** |
| Label ground-truth | Tidak ada | **Ada (`conditions`)** |
| Node Firebase | `aws_data/AWS_TPST_01` | **`aws_data/AWS_TPST_VC`** |
| Skrip konversi | `generate_data.py` | **`convert_visual_crossing.py`** |

---

## Struktur Folder

```
aws-svm-pejantan-vc/
├── config.py                    -> konfigurasi, ambang THI, pelabelan, parameter model
├── convert_visual_crossing.py   -> CSV Visual Crossing (imperial) -> skema AWS (SI)
├── fetch_visual_crossing.py     -> unduh data baru dari Visual Crossing (opsional)
├── preprocess.py                -> bersihkan -> fitur 13 dimensi -> X(t) -> y(t+1)
├── train_svm.py                 -> evaluasi honest 80/20 + pelatihan final 100%
├── predict.py                   -> inferensi t+1 jam -> latest_prediction.json + Firebase
├── upload_to_firebase.py        -> unggah data mentah ke node AWS_TPST_VC
├── data/
│   ├── visual_crossing/         -> 3 CSV mentah dari Visual Crossing
│   ├── raw_history.csv          -> data riil per jam, satuan AWS
│   └── dataset_aws.csv          -> dataset supervisi per jam
├── models/
│   ├── svm_classifier.pkl       -> SVC 5 kelas cuaca
│   ├── svm_regressor.pkl        -> 4 SVR (suhu, RH, angin, hujan)
│   ├── scaler.pkl               -> StandardScaler
│   ├── model_meta.json          -> metrik & parameter model
│   └── latest_prediction.json   -> snapshot prediksi untuk Streamlit
└── .github/workflows/
    ├── train_model.yml          -> pelatihan mingguan (Minggu 03:00 WIB)
    └── predict_hourly.yml       -> prediksi tiap jam (menit ke-5)
```

---

## Pipeline Singkat

```powershell
cd "C:\Users\LENOVO\Documents\Tugas Akhir\aws-svm-pejantan-vc"

..\streamlit_app\venv\Scripts\python.exe convert_visual_crossing.py
..\streamlit_app\venv\Scripts\python.exe preprocess.py
..\streamlit_app\venv\Scripts\python.exe train_svm.py
..\streamlit_app\venv\Scripts\python.exe predict.py

$env:FIREBASE_DB_URL = "https://kandang-ayam-svm-default-rtdb.asia-southeast1.firebasedatabase.app"
..\streamlit_app\venv\Scripts\python.exe upload_to_firebase.py
```

Panduan lengkap (termasuk setup GitHub Actions Secrets dan verifikasi di UI)
terdapat di **`PANDUAN_VISUAL_CROSSING.md`** di folder utama.

---

## Hasil Evaluasi

Diuji pada split temporal 80% (14 Agu - 27 Okt 2026) vs 20% (27 Okt - 14 Nov 2026):

| Metrik | Nilai |
|---|---|
| SVC accuracy | 0,5919 |
| SVC weighted F1 | 0,5900 |
| Recall kelas hujan | 0,5323 |
| SVR suhu | MAE 0,4958 °C / RMSE 0,6961 |
| SVR kelembapan | MAE 2,479 %RH / RMSE 3,3703 |
| SVR kecepatan angin | MAE 1,5030 km/j / RMSE 2,4129 |
| SVR curah hujan | MAE 0,1830 mm / RMSE 0,4834 |

**Catatan jujur untuk laporan:** klasifikasi berada pada angka yang relatif
moderate karena bagian tersulit adalah *onset hujan* (33 dari 72 jam hujan
dimulai dari kondisi kering). Sebagai pembanding, model yang memprediksi kelas
cuaca pada **jam yang sama** (bukan t+1) mencapai akurasi 0,95 — itu batas
puncaknya, bukan t+1. Regresi jauh lebih stabil (MAE suhu 0,50 °C pada rentang
21-37 °C).

Artefak yang dideploy dilatih pada 100% data historis. Alasannya dijelaskan
di bagian 4.1 `PANDUAN_VISUAL_CROSSING.md`.

---

## Pengaruh Fitur `cloudcover`

Diuji dengan rolling-origin validation (4 fold):

| Konfigurasi | Akurasi | Weighted F1 |
|---|---|---|
| 12 fitur (tanpa `cloudcover`) | 0,5028 | 0,4420 |
| **13 fitur (dengan `cloudcover`)** | **0,7522** | **0,7387** |

Label `conditions` dari Visual Crossing ditentukan Provider terutama dari
tutupan awan, sehingga fitur ini sangat menentukan.

> `precipprob` sengaja tidak dipakai karena merupakan probabilitas turunan dari
> kondisi cuaca yang sama (label leakage).

---

## Aturan `.gitignore`

`serviceAccountKey.json` tidak boleh di-commit. Pada GitHub Actions, gunakan
secret `FIREBASE_CREDENTIALS` berisi isi JSON service account dalam satu baris.
