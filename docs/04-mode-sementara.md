# Mode sementara (alat belum selesai)

Gunakan urutan ini sampai modul AWS terpasang penuh.

## Langkah 1 — Dashboard & prediksi simulasi

1. `dashboard/setup_windows.ps1`
2. Pipeline cuaca simulasi (lihat [02-pipeline-firebase.md](02-pipeline-firebase.md)) hingga `models/latest_prediction.json` ada.
3. `streamlit run app.py`
4. Pilih lokasi **AWS_TPST_VC** atau **AWS_TPST_01**:
   - VC: grafik dari CSV Visual Crossing (tanpa ESP)
   - TPST_01: realtime **AWS Error**, prediksi & riwayat dari simulasi/Firebase

## Langkah 2 — Pipeline PLTS (opsional untuk demo)

Jalankan sekali `plts-offgrid` agar menu PLTS tidak kosong.

## Langkah 3 — Siapkan firmware (tanpa upload)

Isi `config_secrets.h` di folder UNDIP atau Hotspot; uji WiFi/Firebase nanti saat PCB siap.

## Langkah 4 — Setelah alat jadi

1. Upload sketsa yang sesuai jaringan.
2. Pastikan `AWS_Monitoring/terkini` hidup.
3. Buka dashboard — **AWS Error** hilang, metrik realtime terisi.
4. (Opsional) Sinkronkan riwayat ESP ke pipeline untuk pelatihan ulang SVM.
