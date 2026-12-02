# Firmware ESP32

## Perpustakaan Arduino

Instal lewat Library Manager:

- Firebase ESP Client (Mobizt) + addons TokenHelper & RTDBHelper
- Adafruit BME280, BH1750, INA226_WE, TinyGPSPlus, LiquidCrystal I2C

Board: **ESP32 Dev Module**, partition default.

## Kredensial

1. Salin `firmware/esp32-aws/config_secrets.example.h` menjadi `config_secrets.h` di folder sketsa yang Anda pakai (sudah disalin dari referensi dengan nilai proyek Anda).
2. Untuk **UNDIPConnect**, set `WIFI_SSID` ke `UNDIPConnect` dan password akun UNDIP.
3. Untuk **hotspot HP**, set `WIFI_SSID` / `WIFI_PASSWORD` sesuai hotspot ponsel.
4. `API_KEY`, `DATABASE_URL`, `USER_EMAIL`, `USER_PASSWORD` mengikuti proyek Firebase yang sama dengan dashboard.

## Upload sketsa

- Kampus: buka `ambil_DataESP32_UNDIP/ambil_DataESP32_UNDIP.ino` → Upload.
- Hotspot: buka `ambil_DataESP32_Hotspot/ambil_DataESP32_Hotspot.ino` → Upload.

## Perilaku upload (1 menit)

Konstanta `SEND_INTERVAL_MS = 60000`. Setiap siklus:

1. Baca semua sensor
2. Append log SD
3. `setJSON` ke `/AWS_Monitoring/terkini`
4. `pushJSON` ke `/AWS_Monitoring/riwayat`

## Verifikasi Firebase

Di Firebase Console → Realtime Database, pastikan node `AWS_Monitoring/terkini/cuaca/suhu_c` terbarui tiap menit.

## Troubleshooting

| Gejala | Perbaikan |
|--------|-----------|
| WiFi gagal | SSID/password, captive portal UNDIP, jarak AP |
| `[FIREBASE ERR]` | Email auth di Firebase, rules DB, API key |
| Sensor 0 | Cek kabel I2C, alamat BME280 0x76 vs 0x77 |
