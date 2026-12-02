# Konfigurasi Pipeline Prediksi Cuaca SVM — Stasiun AWS_TPST_VC (Visual Crossing)
#
# Berbeda dengan pipeline `aws-svm-pejantan` (data simulasi ESP32), pipeline ini
# memakai data cuaca riil dari Visual Crossing (history API) untuk lokasi
# TPST Universitas Diponegoro, Semarang.
#
# Node Firebase yang digunakan (TERPISAH dari data simulasi AWS_TPST_01):
#   - data mentah  : aws_data/AWS_TPST_VC/history
#   - hasil prediksi: predictions/AWS_TPST_VC

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Identitas stasiun & path
# ---------------------------------------------------------------------------
STATION_ID = "AWS_TPST_VC"
STATION_NAME = "AWS_TPST_VC (Visual Crossing)"
STATION_LOCATION = "TPST Universitas Diponegoro, Semarang"
STATION_OBJECT = "Kandang Ayam Pejantan"
STATION_LAT = -7.048
STATION_LON = 110.435

FIREBASE_HISTORY_PATH = f"aws_data/{STATION_ID}/history"
FIREBASE_PREDICTION_PATH = f"predictions/{STATION_ID}"

#: Folder tempat berkas CSV Visual Crossing mentah diletakkan.
VISUAL_CROSSING_DIR = BASE_DIR / "data" / "visual_crossing"

#: Berkas CSV hasil konversi ke skema AWS (satu baris per jam).
RAW_HISTORY_CSV = BASE_DIR / "data" / "raw_history.csv"

#: Berkas dataset supervisi per jam (12 fitur -> t+1).
DATASET_CSV = BASE_DIR / "data" / "dataset_aws.csv"

#: Folder artefak model.
MODELS_DIR = BASE_DIR / "models"
SVM_CLASSIFIER_PKL = MODELS_DIR / "svm_classifier.pkl"
SVM_REGRESSOR_PKL = MODELS_DIR / "svm_regressor.pkl"
SCALER_PKL = MODELS_DIR / "scaler.pkl"
MODEL_META_JSON = MODELS_DIR / "model_meta.json"
LATEST_PREDICTION_JSON = MODELS_DIR / "latest_prediction.json"

# ---------------------------------------------------------------------------
# Faktor konversi satuan Visual Crossing -> satuan AWS (SI)
# ---------------------------------------------------------------------------
#: Visual Crossing memakai Fahrenheit; AWS memakai Celsius.
F_TO_C = 5.0 / 9.0

#: Visual Crossing memakai inci; AWS memakai milimeter.
INCH_TO_MM = 25.4

#: Visual Crossing memakai mil/jam; AWS memakai km/jam.
MPH_TO_KMH = 1.609344

#: Visual Crossing `solarradiation` dalam W/m^2; BH1750-reported lux ~ W/m^2 x 126,7
#: (faktor konversi standar untuk radiasi matahari di bawah Clear Sky).
W_M2_TO_LUX = 126.7

#: Batas kelayakan fisis sensor iklim mikro tropis (outlier filtering).
PHYSICAL_LIMITS = {
    "suhu": (-10.0, 60.0),            # °C
    "kelembapan": (0.0, 100.0),       # % RH
    "tekanan": (800.0, 1100.0),       # hPa
    "cahaya": (0.0, 200000.0),        # lux
    "hujan": (0.0, 200.0),            # mm
    "kecepatan_angin": (0.0, 60.0),   # km/jam
}

# ---------------------------------------------------------------------------
# Fitur & target model
# ---------------------------------------------------------------------------
#: 13 fitur masukan model (6 dasar + 6 turunan temporal kausal + tutupan awan).
#:
#: `cloudcover` (% tutupan awan) ditambahkan karena pada data Visual Crossing
#: label kelas cuaca ditentukan Provider dari tutupan awan + presipitasi.
#: Tanpa fitur ini akurasi klasifikasi turun dari 0,75 menjadi 0,50 pada
#: uji rolling-origin (lihat PANDUAN_VISUAL_CROSSING.md).
#:
#: Catatan: `precipprob` sengaja TIDAK dipakai. Kolom tersebut merupakan
#: probabilitas hujan yang diturunkan Provider dari kondisi cuaca yang sama,
#: sehingga pemakaiannya menyebabkan kebocoran label (label leakage).
FEATURE_COLS = [
    "suhu",
    "kelembapan",
    "tekanan",
    "cahaya",
    "hujan",
    "kecepatan_angin",
    "temp_change_1h",
    "humidity_change_1h",
    "pressure_change_1h",
    "rain_sum_3h",
    "temp_avg_3h",
    "humidity_avg_3h",
    "cloudcover",
]

#: Variabel target yang diprediksi Support Vector Regressor.
REGRESSION_TARGETS = ["suhu", "kelembapan", "kecepatan_angin", "hujan"]

#: Jumlah kelas cuaca yang dipakai (harus sama dengan label_from_conditions).
WEATHER_CLASSES = [
    "Cerah",
    "Berawan",
    "Hujan Sedang",
    "Hujan Ringan",
    "Hujan Lebat",
]

# ---------------------------------------------------------------------------
# Ambang batas stres panas (heat stress) ayam pejantan
# ---------------------------------------------------------------------------
SUHU_PANAS_WASPADA = 29.5   # °C -> mulai gerah, nafsu makan mulai turun
SUHU_PANAS_BAHAYA = 31.0    # °C -> ayam malas makan, wajib nyalakan kipas penuh
THI_WASPADA = 78.0          # indeks THI mulai masuk zona waspada stres panas
THI_BAHAYA = 82.0           # indeks THI zona bahaya stres panas unggas

#: Curah hujan (mm/jam) yang memisahkan "Hujan Ringan" dari "Hujan Lebat".
#: Dikalibrasi terhadap distribusi data Visual Crossing 14 Agu 2026 - 14 Nov 2026
#: (72 jam dengan kondisi "Rain"; 10 jam di atas ambang 1,5 mm/jam).
HUJAN_LEBAT_MM = 1.5

#: Ambang humidity (%) untuk membedakan "Hujan Sedang" dari "Hujan Ringan".
HUJAN_SEDANG_RH = 86.0

# ---------------------------------------------------------------------------
# Kebijakan pelatihan model
# ---------------------------------------------------------------------------
#: Kernel & C untuk Support Vector Classifier.
#:
#: Kernel linear dipilih karena hasil rolling-origin validation (4 fold) pada
#: data Visual Crossing menunjukkan:
#:   - linear, C=1        -> akurasi 0,752 | weighted F1 0,739
#:   - rbf,    C=1        -> akurasi 0,698 | weighted F1 0,672
#: Data cuaca 13 dimensi bersifat hampir linear terhadap kelas cuaca, sehingga
#: kernel linear generalisasi lebih baik dan tidak mengoverfit kelas minoritas.
SVC_KERNEL = "linear"
SVC_C = 1.0

#: Bobot kelas untuk SVC.
#:
#: `balanced` dipakai karena kelas hujan hanya sekitar 3,2% dari total data (72
#: dari 2230 jam). Tanpa bobot kelas, recall kelas hujan pada uji rolling-origin
#: hanya 0,0 - model selalu menebak "Berawan". Dengan `balanced`, recall
#: kelas hujan naik ke 0,50 pada harga akurasi turun dari 0,75 menjadi 0,71.
SVC_CLASS_WEIGHT = "balanced"

#: Fraksi data awal (terlama) yang dipakai untuk melatih model final.
#:
#: PENTING: 1,0 berarti model final dilatih pada SELURUH data historis,
#: bukan 80%. Alasan: pada rentang 14 Agu - 27 Okt 2026 hanya ada 10 jam
#: hujan, sedangkan 62 jam hujan lainnya berada setelah batas 80%. Bila
#: model hanya dilatih pada 80% awal, model tidak pernah melihat contoh
#: kelas "Hujan Lebat" sama sekali. Evaluasi Honest tetap dilakukan pada
#: split temporal 80/20 dan dilaporkan di `model_meta.json` sebagai
#: `holdout_metrics`, sedangkan artefak yang dideploy dilatih pada 100% data.
TRAIN_FRACTION = 1.0

#: Minimum sampel per kelas agar cross-validation stratified valid.
MIN_PER_CLASS = 5

#: Minimum total sampel sebelum pelatihan dianggap layak.
MIN_SAMPLES = 120


def calculate_thi(temp_c: float, rh_pct: float) -> float:
    """
    Menghitung Temperature-Humidity Index (THI) untuk ternak unggas.
    Formula standar NRC / Thom:
    THI = (1.8 * T + 32) - [(0.55 - 0.0055 * RH) * (1.8 * T - 26)]
    """
    t_f = 1.8 * temp_c + 32.0
    thi = t_f - ((0.55 - 0.0055 * rh_pct) * (1.8 * temp_c - 26.0))
    return round(float(thi), 2)


def label_from_conditions(conditions: str, curah_hujan_mm: float) -> str:
    """Tentukan kelas cuaca dari ground-truth Visual Crossing.

    Berbeda dengan pipeline simulasi yang memakai ambang sintetis, pipeline ini
    memakai kolom `conditions` resmi dari Visual Crossing sebagai label dasar
    karena kolom tersebut merupakan pengamatan ground-truth Provider. Curah
    hujan (mm/jam) hanya dipakai untuk memisahkan "Hujan Ringan" dari
    "Hujan Lebat".

    - `Clear`                        -> Cerah
    - `Partially cloudy`             -> Berawan
    - `Overcast`                     -> Hujan Sedang
    - `Rain` / `Rain, <apa pun>`     -> Hujan Ringan / Hujan Lebat
    """
    text = (conditions or "").strip().lower()

    if "rain" in text:
        if curah_hujan_mm >= HUJAN_LEBAT_MM:
            return "Hujan Lebat"
        if curah_hujan_mm > 0.0:
            return "Hujan Ringan"
        # Curah hujan 0 mm tetapi Provider menandai "Rain" (mendung tanpa hujan).
        return "Hujan Ringan"

    if "overcast" in text:
        return "Hujan Sedang"
    if "cloudy" in text:
        return "Berawan"
    return "Cerah"


def label_from_features(hujan: float, kelembapan: float, cahaya: float) -> str:
    
    if hujan >= HUJAN_LEBAT_MM:
        return "Hujan Lebat"
    if 0.2 <= hujan < HUJAN_LEBAT_MM and kelembapan >= HUJAN_SEDANG_RH:
        return "Hujan Sedang"
    if 0.2 <= hujan < HUJAN_LEBAT_MM:
        return "Hujan Ringan"
    if hujan < 0.2 and (kelembapan >= 76.0 or cahaya <= 2000.0):
        return "Berawan"
    return "Cerah"


def build_recommendation(pred_class: str, pred_num: dict) -> dict:
    """
    Menyusun status kenyamanan & rekomendasi operasional khusus ayam pejantan:
    - Ayam pejantan tahan suhu dingin (tidak perlu pemanas saat dingin).
    - Fokus utama adalah mencegah stres panas (THI & suhu tinggi).
    - Prediksi hujan hanya ditampilkan sebagai informasi cuaca.
    """
    suhu_pred = float(pred_num.get("suhu", 28.0))
    rh_pred = float(pred_num.get("kelembapan", 70.0))
    hujan_pred = float(pred_num.get("hujan", 0.0))

    thi_pred = calculate_thi(suhu_pred, rh_pred)
    recs = []

    # 1. Informasi cuaca & hujan (informatif saja)
    if pred_class in ["Hujan Lebat", "Hujan Ringan", "Hujan Sedang"]:
        weather_info = (
            f"Info Cuaca: Diprediksi {pred_class} (curah hujan ~{hujan_pred:.1f} mm). "
            "Ayam pejantan tahan suhu dingin, cukup pastikan ventilasi tetap lancar."
        )
    else:
        weather_info = f"Info Cuaca: Diprediksi {pred_class}."
    recs.append(weather_info)

    # 2. Evaluasi stres panas (THI & suhu) -> kontrol kipas kandang
    if suhu_pred >= SUHU_PANAS_BAHAYA or thi_pred >= THI_BAHAYA:
        heat_status = "BAHAYA STRES PANAS"
        fan_action = "NYALAKAN KIPAS PENUH (100%)"
        recs.append(
            f"[PERINGATAN PANAS] Suhu prediksi {suhu_pred:.1f}°C (THI: {thi_pred}). "
            "Ayam pejantan berisiko stres panas dan mogok makan! "
            "Segera nyalakan seluruh kipas exhaust/blower agar kandang adem dan pastikan air minum lancar."
        )
    elif suhu_pred >= SUHU_PANAS_WASPADA or thi_pred >= THI_WASPADA:
        heat_status = "WASPADA PANAS"
        fan_action = "NYALAKAN KIPAS SEDANG (50-75%)"
        recs.append(
            f"[WASPADA GERAH] Suhu prediksi {suhu_pred:.1f}°C (THI: {thi_pred}). "
            "Nyalakan kipas sirkulasi untuk menjaga suhu kandang tetap adem agar nafsu makan ayam tidak turun."
        )
    else:
        heat_status = "NYAMAN (AMAN)"
        fan_action = "VENTILASI NORMAL / MINIMAL"
        recs.append(
            f"[KONDISI NYAMAN] Suhu prediksi {suhu_pred:.1f}°C (THI: {thi_pred}). "
            "Suhu ideal untuk ayam pejantan (tahan dingin, tidak perlu pemanas). "
            "Kipas cukup mode sirkulasi normal."
        )

    return {
        "thi_forecast": thi_pred,
        "heat_stress_status": heat_status,
        "fan_recommendation": fan_action,
        "messages": recs,
    }
