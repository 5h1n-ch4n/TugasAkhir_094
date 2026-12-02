"""Path dan parameter pipeline PLTS SVM."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

RAW_CSV = DATA_DIR / "ina226_records.csv"
DATASET_CSV = DATA_DIR / "plts_dataset.csv"
SVM_CLASSIFIER_PKL = MODELS_DIR / "plts_svm_classifier.pkl"
SCALER_PKL = MODELS_DIR / "plts_scaler.pkl"
MODEL_META_JSON = MODELS_DIR / "plts_model_meta.json"
LATEST_PREDICTION_JSON = MODELS_DIR / "plts_latest_prediction.json"

from common import FEATURE_COLS, CLASS_LABELS  # noqa: E402
