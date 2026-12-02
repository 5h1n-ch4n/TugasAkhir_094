# PLTS Off-Grid — Pipeline SVM

Modul **SVM INA226** untuk monitoring daya PLTS off-grid (panel 100 Wp, bateri 12 V). Data default = **simulasi realistis**, bukan klaim lapangan.

## Kelas operasional (SVC)

| Kode | Label | Alarm |
|------|-------|-------|
| 0 | MALAM | — |
| 1 | NORMAL | — |
| 2 | IRADIASI_RENDAH | — |
| 3 | PENURUNAN_DAYA | ✅ |
| 4 | CHARGING_DIBATASI | — |
| 5 | GANGGUAN | ✅ |

## Fitur (12 kolom, jendela 6 × 10 s)

`V, I, P`, rata-rata jendela, `P_std`, delta 10 s, encoding jam siklik.

## Menjalankan penuh

```bash
cd plts-svm-offgrid
pip install -r requirements.txt
python generate_data.py
python preprocess.py
python train_svm.py
python predict.py
```

`train_svm.py` melakukan **subsample stratified** (maks. 600 sampel/kelas) agar pelatihan SVC selesai dalam hitungan detik.

## Artefak

- `models/plts_svm_classifier.pkl`
- `models/plts_model_meta.json`
- `models/plts_latest_prediction.json` ← dibaca Streamlit (**Coop Master** → menu *Monitoring PLTS*)

## Integrasi Streamlit

Tidak perlu mengubah folder `aws-svm-pejantan/` atau `ambil_DataESP32/`. Aplikasi membaca path relatif `../plts-svm-offgrid/models/` via `streamlit_app/app_config.py`.

Panduan lengkap: `../PANDUAN_JALANKAN_COOP_MASTER.md`.
