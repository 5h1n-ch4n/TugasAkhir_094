# Ikhtisar sistem

## Alur data

Sensor di modul AWS (ESP32) membaca BME280, BH1750, INA226, anemometer, rain gauge, dan GPS. Setiap **1 menit**, firmware menulis:

- `/AWS_Monitoring/terkini` — cuaca & daya untuk tampilan realtime di web
- `/AWS_Monitoring/riwayat/<pushKey>` — arsip per menit
- Berkas CSV di kartu SD (jika terpasang)

Pipeline Python (`pipelines/cuaca-simulasi` atau data riil ESP) melatih SVM, lalu menulis prediksi ke `predictions/{station_id}` dan riwayat olahan ke `aws_data/{station_id}/history`.

Dashboard `dashboard/` membaca Firebase (REST atau Admin SDK) dan menampilkan THI, rekomendasi kipas, prediksi, PLTS, serta riwayat.

## Dua profil WiFi firmware

| Sketsa | Folder | Kapan dipakai |
|--------|--------|----------------|
| UNDIPConnect | `firmware/esp32-aws/ambil_DataESP32_UNDIP/` | Di kampus / jaringan UNDIP |
| Hotspot HP | `firmware/esp32-aws/ambil_DataESP32_Hotspot/` | Lapangan saat tidak ada UNDIPConnect |

Kredensial WiFi & Firebase di `config_secrets.h` (sama pola dengan referensi `monitoring-kandang-ayam`).

## Mode sementara (alat belum jadi)

Lihat [04-mode-sementara.md](04-mode-sementara.md). Ringkasnya: jalankan pipeline simulasi + dashboard; bagian realtime AWS sengaja menampilkan **AWS Error** sampai ESP32 aktif.
