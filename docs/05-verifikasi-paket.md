# Verifikasi paket (anti korup / file hilang)

Jalankan skrip ini dari root **Tugas Akhir (PLS FINAL)**:

```powershell
python scripts/verify_package.py
```

Skrip memeriksa:

- Semua modul dashboard dapat dikompilasi (`compileall`)
- Firmware `.ino` punya satu definisi `SEND_INTERVAL_MS = 60000`
- Model SVM & JSON prediksi ada di `pipelines/*/models/`
- `serviceAccountKey.json` ada (untuk Admin SDK)
- Dokumen tutorial `docs/00`–`04` ada

## Cek manual cepat

1. **Firebase** — Console → `AWS_Monitoring/terkini` terisi setelah ESP32 uplink
2. **Dashboard** — login → Dashboard → pilih `AWS_TPST_VC` → grafik muncul
3. **ESP32** — Serial Monitor: `WiFi OK`, `[FIREBASE OK]` tiap 60 detik
