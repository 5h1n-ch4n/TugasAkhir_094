<<<<<<< HEAD
# Tugas Akhir (PLS FINAL) — Monitoring Kandang Ayam

Paket lengkap tugas akhir: **firmware ESP32** (2 profil WiFi), **pipeline** olah data → Firebase, **dashboard Streamlit Kandang Monitor**.

**Mahasiswa:** Muhammad Haikal Karim — NIM 21060122130094  
Teknik Elektro, Universitas Diponegoro.

Salinan folder ini juga diselaraskan ke **`Tugas Akhir Final`** (root terpisah di Explorer Anda) dengan isi identik.

---

## Struktur folder

```
Tugas Akhir (PLS FINAL)/
├── README.md                 ← Anda di sini
├── docs/                     ← Tutorial 00–05 + verifikasi
├── scripts/verify_package.py ← Cek file tidak korup/hilang
├── firmware/esp32-aws/
│   ├── ambil_DataESP32_UNDIP/    WiFi UNDIPConnect, upload 1 menit
│   └── ambil_DataESP32_Hotspot/  WiFi hotspot HP, upload 1 menit
├── pipelines/
│   ├── cuaca-simulasi/           SVM + simulasi AWS_TPST_01
│   ├── cuaca-visual-crossing/    Data riil AWS_TPST_VC
│   └── plts-offgrid/             Monitoring energi surya
├── dashboard/                  Streamlit Kandang Monitor
└── .github/workflows/          CI pelatihan SVM (opsional)
```

---

## Mulai baca (urutan disarankan)

| No | Dokumen | Isi |
|----|---------|-----|
| 00 | [docs/00-ikhtisar.md](docs/00-ikhtisar.md) | Alur data ESP32 → Firebase → dashboard |
| 01 | [docs/01-firmware-esp32.md](docs/01-firmware-esp32.md) | Upload Arduino, library, UNDIP vs Hotspot |
| 02 | [docs/02-pipeline-firebase.md](docs/02-pipeline-firebase.md) | generate → train → predict → upload |
| 03 | [docs/03-dashboard-streamlit.md](docs/03-dashboard-streamlit.md) | Instalasi & menu aplikasi |
| 04 | [docs/04-mode-sementara.md](docs/04-mode-sementara.md) | **Alat belum jadi** — AWS Error + simulasi |
| 05 | [docs/05-verifikasi-paket.md](docs/05-verifikasi-paket.md) | Skrip cek kelengkapan |

Tutorial per subfolder: `firmware/esp32-aws/README.md`, `dashboard/README.md`, `pipelines/README.md`, serta `pipelines/*/README.md`.

---

## Mulai cepat (dashboard, alat belum siap)

```powershell
cd "Tugas Akhir (PLS FINAL)\dashboard"
.\setup_windows.ps1
streamlit run app.py
```

Pilih stasiun **AWS_TPST_VC** (data Visual Crossing) atau **AWS_TPST_01** (realtime tampil **AWS Error** sampai ESP hidup; prediksi simulasi tetap jalan).

---

## Keamanan

Jangan commit: `config_secrets.h`, `secrets.toml`, `serviceAccountKey.json`, `.auth_db.json`. Lihat `.gitignore`.

---

## Verifikasi integritas

```powershell
python scripts/verify_package.py
```

Harus mencetak `VERIFIKASI OK`.
=======
# TugasAkhir_094
>>>>>>> 5951b8703011a726f660977ac03d05d3a1ef3322
