/* Profil: UNDIPConnect (kampus) — atur WIFI_* di config_secrets.h */
#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <SPI.h>
#include <SD.h>

// Library Sensor & Display
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <BH1750.h>
#include <INA226_WE.h>
#include <TinyGPSPlus.h>
#include <LiquidCrystal_I2C.h>

// Library Firebase (Mobizt - Firebase ESP Client)
#include <Firebase_ESP_Client.h>
#include "addons/TokenHelper.h"
#include "addons/RTDBHelper.h"

// =========================================================================
// 1. KONFIGURASI WIFI & FIREBASE REALTIME DATABASE
// =========================================================================
// Simpan kredensial di config_secrets.h lokal (jangan commit file tersebut).
// Salin config_secrets.example.h menjadi config_secrets.h lalu isi nilainya.
#if __has_include("config_secrets.h")
  #include "config_secrets.h"
#else
  #error "Buat config_secrets.h dari config_secrets.example.h dan isi kredensial lokal."
#endif

#ifndef WIFI_SSID
  #error "WIFI_SSID belum diatur di config_secrets.h"
#endif
#ifndef WIFI_PASSWORD
  #error "WIFI_PASSWORD belum diatur di config_secrets.h"
#endif
#ifndef API_KEY
  #error "API_KEY belum diatur di config_secrets.h"
#endif
#ifndef DATABASE_URL
  #error "DATABASE_URL belum diatur di config_secrets.h"
#endif
#ifndef USER_EMAIL
  #error "USER_EMAIL belum diatur di config_secrets.h"
#endif
#ifndef USER_PASSWORD
  #error "USER_PASSWORD belum diatur di config_secrets.h"
#endif

// =========================================================================
// 2. DEFINISI PIN SESUAI SKEMATIK & PCB (PCBAWSbaru)
// =========================================================================
// Bus I2C (BME280, BH1750, INA226, LCD1)
#define I2C_SDA_PIN     21
#define I2C_SCL_PIN     22

// Sensor Digital Interrupt (Anemo1 & RainG1)
#define ANEMO_PIN       27  // Anemo1 Pin 3 -> GPIO27
#define RAIN_PIN        26  // RainG1 Pin 3 -> GPIO26

// GPS GY-NEO6MV2 (U3: TX modul ke IO16, RX modul ke IO17)
#define GPS_RX_PIN      16  // ESP32 RX2 <- TX GPS
#define GPS_TX_PIN      17  // ESP32 TX2 -> RX GPS
#define GPS_BAUD        9600

// Modul MicroSD SPI (SDCard1)
#define SD_CS_PIN       5
#define SD_MOSI_PIN     23
#define SD_MISO_PIN     19
#define SD_SCK_PIN      18

// Catatan: WindDrct1 (IO13, IO14), soil1 (IO34), dan PHtanah1 (IO32, IO33) tidak digunakan.

// =========================================================================
// 3. KONSTANTA KALIBRASI & ALAMAT I2C
// =========================================================================
#define BME280_ADDR     0x76    // Ubah ke 0x77 jika modul BME280 menggunakan alamat alternatif
#define BH1750_ADDR     0x23    // ADDR floating di PCB -> alamat default 0x23
#define INA226_ADDR     0x40    // Default A0=GND, A1=GND -> 0x40
#define LCD_ADDR        0x27    // Ubah ke 0x3F jika LCD tidak tampil

// Kalibrasi Anemometer & Rain Gauge (sesuaikan dengan spesifikasi fisik sensor Anda)
const float ANEMO_FACTOR_MS = 0.0875; // m/s per pulsa/detik (contoh standar cup anemometer)
const float RAIN_MM_PER_TIP = 0.20;   // 0.2 mm curah hujan per 1 kali jungkitan (tip)

// Interval pengiriman ke Firebase & update tampilan LCD
const unsigned long SEND_INTERVAL_MS = 60000; // Kirim & simpan riwayat setiap 1 menit
const unsigned long LCD_INTERVAL_MS  = 2500; // Ganti halaman LCD setiap 2.5 detik

// =========================================================================
// 4. INISIALISASI OBJEK PERANGKAT & FIREBASE
// =========================================================================
Adafruit_BME280 bme;
BH1750 lightMeter(BH1750_ADDR);
INA226_WE ina226 = INA226_WE(INA226_ADDR);
TinyGPSPlus gps;
LiquidCrystal_I2C lcd(LCD_ADDR, 16, 2);

FirebaseData fbdo;
FirebaseAuth auth;
FirebaseConfig config;

// Status kesiapan perangkat keras
bool bmeReady    = false;
bool bh1750Ready = false;
bool inaReady    = false;
bool sdReady     = false;
bool signupOK    = false;

// Variabel Interrupt untuk Anemometer & Rain Gauge
volatile uint32_t anemoPulseCount = 0;
volatile uint32_t lastAnemoMicros = 0;

volatile uint32_t rainPulseCount  = 0;
volatile uint32_t lastRainMicros  = 0;

float totalRainfallMM = 0.0;

// Timer non-blocking
unsigned long lastSendMillis = 0;
unsigned long lastLcdMillis  = 0;
uint8_t lcdPage = 0;

// Variabel penampung data pembacaan terakhir
struct SensorData {
  float temperatureC;
  float humidityPct;
  float pressureHpa;
  float lightLux;
  float windSpeedMs;
  float windSpeedKmh;
  float rainIntervalMm;
  float rainTotalMm;
  float busVoltageV;
  float currentMa;
  float powerMw;
  double latitude;
  double longitude;
  double altitudeM;
  uint32_t satellites;
  bool gpsValid;
  String timestamp;
} currentData;

// =========================================================================
// 5. INTERRUPT SERVICE ROUTINES (ISR)
// =========================================================================
void IRAM_ATTR onAnemoPulse() {
  uint32_t now = micros();
  // Debounce 5 ms (5000 us)
  if (now - lastAnemoMicros > 5000) {
    anemoPulseCount++;
    lastAnemoMicros = now;
  }
}

void IRAM_ATTR onRainPulse() {
  uint32_t now = micros();
  // Debounce 50 ms (50000 us) untuk mekanik tipping bucket
  if (now - lastRainMicros > 50000) {
    rainPulseCount++;
    lastRainMicros = now;
  }
}

// =========================================================================
// 6. FUNGSI INISIALISASI KONEKSI & PERIFERAL
// =========================================================================
void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Menghubungkan ke UNDIPConnect: ");
  Serial.println(WIFI_SSID);

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Connect WiFi...");

  uint8_t retry = 0;
  while (WiFi.status() != WL_CONNECTED && retry < 40) {
    delay(500);
    Serial.print(".");
    retry++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Terhubung! IP: " + WiFi.localIP().toString());
    lcd.setCursor(0, 1);
    lcd.print("WiFi OK!");
  } else {
    Serial.println("\nGagal terhubung WiFi. Akan dicoba ulang otomatis.");
    lcd.setCursor(0, 1);
    lcd.print("WiFi Retry...");
  }
  delay(1000);
}

void setupFirebase() {
  config.api_key = API_KEY;
  config.database_url = DATABASE_URL;

  // Metode 1: Autentikasi Email & Password (Direkomendasikan)
  auth.user.email = USER_EMAIL;
  auth.user.password = USER_PASSWORD;

  /*
   * Metode 2 (Opsional): Jika Anda memakai Database Secret (Legacy Token)
   * Hapus baris API_KEY, USER_EMAIL, USER_PASSWORD di atas, lalu aktifkan 2 baris di bawah:
   * config.database_url = DATABASE_URL;
   * config.signer.tokens.legacy_token = "ISI_DATABASE_SECRET_ANDA";
   */

  config.token_status_callback = tokenStatusCallback;
  Firebase.reconnectNetwork(true);
  fbdo.setBSSLBufferSize(4096, 1024);

  Firebase.begin(&config, &auth);
  signupOK = true;
  Serial.println("Firebase Realtime Database diinisialisasi.");
}

void initSDCard() {
  SPI.begin(SD_SCK_PIN, SD_MISO_PIN, SD_MOSI_PIN, SD_CS_PIN);
  if (SD.begin(SD_CS_PIN)) {
    sdReady = true;
    Serial.println("MicroSD Card siap.");
    if (!SD.exists("/aws_log.csv")) {
      File file = SD.open("/aws_log.csv", FILE_WRITE);
      if (file) {
        file.println("Timestamp,Temp_C,Hum_Pct,Press_hPa,Lux,Wind_ms,Wind_kmh,Rain_Int_mm,Rain_Tot_mm,Volt_V,Curr_mA,Power_mW,Lat,Lon,Alt_m,Sats");
        file.close();
      }
    }
  } else {
    sdReady = false;
    Serial.println("MicroSD tidak terdeteksi (logging SD dilewati).");
  }
}

// =========================================================================
// 7. SETUP UTAMA
// =========================================================================
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== MEMULAI AUTOMATIC WEATHER STATION (ESP32) ===");

  // Inisialisasi I2C pada pin PCB (SDA=21, SCL=22)
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);

  // Inisialisasi LCD I2C
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("AWS ESP32 Boot");

  // Inisialisasi UART2 untuk GPS GY-NEO6MV2
  Serial2.begin(GPS_BAUD, SERIAL_8N1, GPS_RX_PIN, GPS_TX_PIN);

  // Inisialisasi Pin Interrupt Anemometer & Rain Gauge
  pinMode(ANEMO_PIN, INPUT_PULLUP);
  pinMode(RAIN_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ANEMO_PIN), onAnemoPulse, FALLING);
  attachInterrupt(digitalPinToInterrupt(RAIN_PIN), onRainPulse, FALLING);

  // 1. Cek Sensor BME280
  if (bme.begin(BME280_ADDR, &Wire)) {
    bmeReady = true;
    Serial.println("[OK] Sensor BME280 terdeteksi.");
  } else {
    Serial.println("[ERR] Sensor BME280 gagal terdeteksi!");
  }

  // 2. Cek Sensor BH1750
  if (lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE, BH1750_ADDR, &Wire)) {
    bh1750Ready = true;
    Serial.println("[OK] Sensor BH1750 terdeteksi.");
  } else {
    Serial.println("[ERR] Sensor BH1750 gagal terdeteksi!");
  }

  // 3. Cek Sensor INA226
  if (ina226.init()) {
    inaReady = true;
    // Sesuaikan resistor shunt & arus maksimum modul INA226 Anda (umumnya 0.1 Ohm / R100)
    ina226.setResistorRange(0.1, 3.0); // Shunt 0.1 Ohm, Max Current 3.0 A
    ina226.setAverage(INA226_AVERAGE_16);
    Serial.println("[OK] Sensor INA226 terdeteksi.");
  } else {
    Serial.println("[ERR] Sensor INA226 gagal terdeteksi!");
  }

  // 4. Cek MicroSD Card
  initSDCard();

  // 5. Koneksi WiFi UNDIPConnect & Firebase
  connectWiFi();
  setupFirebase();

  lastSendMillis = millis();
  lastLcdMillis  = millis();
}

// =========================================================================
// 8. PEMBACAAN SENSOR, LCD, SD CARD & PENGIRIMAN FIREBASE
// =========================================================================
void readAllSensors(float intervalSeconds) {
  // --- 1. BME280 ---
  if (bmeReady) {
    currentData.temperatureC = bme.readTemperature();
    currentData.humidityPct  = bme.readHumidity();
    currentData.pressureHpa  = bme.readPressure() / 100.0F;
  } else {
    currentData.temperatureC = 0.0;
    currentData.humidityPct  = 0.0;
    currentData.pressureHpa  = 0.0;
  }

  // --- 2. BH1750 ---
  if (bh1750Ready) {
    currentData.lightLux = lightMeter.readLightLevel();
  } else {
    currentData.lightLux = 0.0;
  }

  // --- 3. INA226 ---
  if (inaReady) {
    ina226.readAndClearFlags();
    currentData.busVoltageV = ina226.getBusVoltage_V();
    currentData.currentMa   = ina226.getCurrent_mA();
    currentData.powerMw     = ina226.getBusPower();
  } else {
    currentData.busVoltageV = 0.0;
    currentData.currentMa   = 0.0;
    currentData.powerMw     = 0.0;
  }

  // --- 4. Anemometer & Rain Gauge (Atomic Copy) ---
  noInterrupts();
  uint32_t pulsesWind = anemoPulseCount;
  anemoPulseCount = 0;
  uint32_t pulsesRain = rainPulseCount;
  rainPulseCount = 0;
  interrupts();

  float rps = (intervalSeconds > 0) ? ((float)pulsesWind / intervalSeconds) : 0.0;
  currentData.windSpeedMs  = rps * ANEMO_FACTOR_MS;
  currentData.windSpeedKmh = currentData.windSpeedMs * 3.6;

  currentData.rainIntervalMm = pulsesRain * RAIN_MM_PER_TIP;
  totalRainfallMM += currentData.rainIntervalMm;
  currentData.rainTotalMm = totalRainfallMM;

  // --- 5. GPS GY-NEO6MV2 ---
  if (gps.location.isValid()) {
    currentData.gpsValid   = true;
    currentData.latitude   = gps.location.lat();
    currentData.longitude  = gps.location.lng();
    currentData.altitudeM  = gps.altitude.meters();
  } else {
    currentData.gpsValid   = false;
    currentData.latitude   = 0.0;
    currentData.longitude  = 0.0;
    currentData.altitudeM  = 0.0;
  }
  currentData.satellites = gps.satellites.isValid() ? gps.satellites.value() : 0;

  if (gps.date.isValid() && gps.time.isValid()) {
    char buf[32];
    snprintf(buf, sizeof(buf), "%04d-%02d-%02d %02d:%02d:%02d UTC",
             gps.date.year(), gps.date.month(), gps.date.day(),
             gps.time.hour(), gps.time.minute(), gps.time.second());
    currentData.timestamp = String(buf);
  } else {
    currentData.timestamp = "Uptime_" + String(millis() / 1000) + "s";
  }
}

void logToSDCard() {
  if (!sdReady) return;
  File file = SD.open("/aws_log.csv", FILE_APPEND);
  if (file) {
    file.printf("%s,%.2f,%.2f,%.2f,%.1f,%.2f,%.2f,%.2f,%.2f,%.3f,%.2f,%.2f,%.6f,%.6f,%.1f,%lu\n",
                currentData.timestamp.c_str(),
                currentData.temperatureC,
                currentData.humidityPct,
                currentData.pressureHpa,
                currentData.lightLux,
                currentData.windSpeedMs,
                currentData.windSpeedKmh,
                currentData.rainIntervalMm,
                currentData.rainTotalMm,
                currentData.busVoltageV,
                currentData.currentMa,
                currentData.powerMw,
                currentData.latitude,
                currentData.longitude,
                currentData.altitudeM,
                currentData.satellites);
    file.close();
  }
}

void sendToFirebase() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi terputus, mencoba menyambung ulang...");
    WiFi.reconnect();
    return;
  }

  if (Firebase.ready() && signupOK) {
    FirebaseJson json;
    json.set("cuaca/suhu_c", currentData.temperatureC);
    json.set("cuaca/kelembaban_persen", currentData.humidityPct);
    json.set("cuaca/tekanan_hpa", currentData.pressureHpa);
    json.set("cuaca/cahaya_lux", currentData.lightLux);
    json.set("cuaca/angin_ms", currentData.windSpeedMs);
    json.set("cuaca/angin_kmh", currentData.windSpeedKmh);
    json.set("cuaca/hujan_interval_mm", currentData.rainIntervalMm);
    json.set("cuaca/hujan_total_mm", currentData.rainTotalMm);

    json.set("daya_ina226/tegangan_v", currentData.busVoltageV);
    json.set("daya_ina226/arus_ma", currentData.currentMa);
    json.set("daya_ina226/daya_mw", currentData.powerMw);

    json.set("gps/valid", currentData.gpsValid);
    json.set("gps/latitude", currentData.latitude);
    json.set("gps/longitude", currentData.longitude);
    json.set("gps/altitude_m", currentData.altitudeM);
    json.set("gps/satelit", (int)currentData.satellites);
    json.set("waktu", currentData.timestamp);

    // Update data real-time terkini pada node /AWS_Monitoring/terkini
    if (Firebase.RTDB.setJSON(&fbdo, "/AWS_Monitoring/terkini", &json)) {
      Serial.println("[FIREBASE] Data terkini berhasil dikirim.");
    } else {
      Serial.println("[FIREBASE ERR] " + fbdo.errorReason());
    }

    // Simpan riwayat log berdasarkan timestamp/push key pada node /AWS_Monitoring/riwayat
    Firebase.RTDB.pushJSON(&fbdo, "/AWS_Monitoring/riwayat", &json);
  }
}

void updateLCD() {
  lcd.clear();
  switch (lcdPage) {
    case 0: // Suhu & Kelembaban (BME280)
      lcd.setCursor(0, 0);
      lcd.printf("T:%.1fC H:%.0f%%", currentData.temperatureC, currentData.humidityPct);
      lcd.setCursor(0, 1);
      lcd.printf("P:%.0fhPa %.0flx", currentData.pressureHpa, currentData.lightLux);
      break;

    case 1: // Angin & Hujan (Anemo1 & RainG1)
      lcd.setCursor(0, 0);
      lcd.printf("Wind:%.1f m/s", currentData.windSpeedMs);
      lcd.setCursor(0, 1);
      lcd.printf("Rain:%.1f mm", currentData.rainTotalMm);
      break;

    case 2: // Daya INA226
      lcd.setCursor(0, 0);
      lcd.printf("V:%.2fV I:%.0fmA", currentData.busVoltageV, currentData.currentMa);
      lcd.setCursor(0, 1);
      lcd.printf("P:%.1f mW", currentData.powerMw);
      break;

    case 3: // GPS & Status WiFi
      lcd.setCursor(0, 0);
      if (currentData.gpsValid) {
        lcd.printf("Lat:%.4f", currentData.latitude);
        lcd.setCursor(0, 1);
        lcd.printf("Lon:%.4f S:%lu", currentData.longitude, currentData.satellites);
      } else {
        lcd.print("GPS Searching...");
        lcd.setCursor(0, 1);
        lcd.print(WiFi.status() == WL_CONNECTED ? "WiFi: Connected" : "WiFi: Offline");
      }
      break;
  }
  lcdPage = (lcdPage + 1) % 4;
}

// =========================================================================
// 9. LOOP UTAMA
// =========================================================================
void loop() {
  // Baca data serial GPS secara kontinu agar buffer NMEA tidak penuh
  while (Serial2.available() > 0) {
    gps.encode(Serial2.read());
  }

  unsigned long now = millis();

  // Update tampilan LCD setiap 2.5 detik
  if (now - lastLcdMillis >= LCD_INTERVAL_MS) {
    lastLcdMillis = now;
    updateLCD();
  }

  // Baca seluruh sensor, simpan ke SD, & kirim ke Firebase setiap 1 menit
  if (now - lastSendMillis >= SEND_INTERVAL_MS) {
    float elapsedSec = (now - lastSendMillis) / 1000.0;
    lastSendMillis = now;

    readAllSensors(elapsedSec);
    logToSDCard();
    sendToFirebase();
  }
}