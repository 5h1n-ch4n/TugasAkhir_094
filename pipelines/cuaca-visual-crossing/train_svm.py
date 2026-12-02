"""
Pelatihan Support Vector Machine (SVC + SVR) untuk stasiun AWS_TPST_VC.

Model yang dilatih:
  * Support Vector Classifier  -> kelas cuaca pada t+1 (5 kelas)
  * Support Vector Regressor  -> suhu, kelembapan, kecepatan angin, curah hujan t+1

Strategi evaluasi & pelatihan (lihat PANDUAN_VISUAL_CROSSING.md):
  1. EVALUASI HONEST: split temporal 80% (data lama) / 20% (data baru).
     Metrik pada data uji ini yang dilaporkan sebagai `holdout_metrics`.
  2. PELATIHAN FINAL: model yang dideploy dilatih pada 100% data historis.
    Langkah ini dilakukan karena pada rentang 14 Agu - 27 Okt 2026 hanya ada 10
    jam hujan, sedangkan 62 jam hujan lainnya berada setelah batas 80%. Bila
    model dilatih hanya pada 80% awal, kelas "Hujan Lebat" tidak pernah terlihat
    model sama sekali.

Jalankan:
    python train_svm.py
"""

from __future__ import annotations

import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR

from config import (
    DATASET_CSV,
    FEATURE_COLS,
    MIN_PER_CLASS,
    MIN_SAMPLES,
    MODEL_META_JSON,
    MODELS_DIR,
    REGRESSION_TARGETS,
    SCALER_PKL,
    SVC_C,
    SVC_CLASS_WEIGHT,
    SVC_KERNEL,
    STATION_ID,
    SVM_CLASSIFIER_PKL,
    SVM_REGRESSOR_PKL,
    TRAIN_FRACTION,
)

#: Konfigurasi SVR per target (kernel, C) - dipertahankan dari pipeline
#: `aws-svm-pejantan` yang sudah tervalidasi pada regresi cuaca.
SVR_CONFIG = {
    "suhu": ("linear", 100.0),
    "kelembapan": ("linear", 100.0),
    "kecepatan_angin": ("linear", 1.0),
    "hujan": ("rbf", 100.0),
}


def load_dataset() -> pd.DataFrame:
    """Baca dataset supervisi per jam."""
    if not os.path.exists(DATASET_CSV):
        raise FileNotFoundError(
            f"Dataset '{DATASET_CSV}' belum ada. Jalankan 'python preprocess.py' dulu."
        )
    return pd.read_csv(DATASET_CSV)


def build_svc(kernel: str, c_value: float, class_weight) -> Pipeline:
    """Susun pipeline SVC (StandardScaler -> SVC) dengan probabilitas."""
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "svc",
                SVC(
                    kernel=kernel,
                    C=c_value,
                    class_weight=class_weight,
                    probability=True,
                    random_state=42,
                ),
            ),
        ]
    )


def build_svr(target: str) -> Pipeline:
    """Susun pipeline SVR untuk satu target numerik."""
    kernel, c_value = SVR_CONFIG[target]
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            ("svr", SVR(kernel=kernel, C=c_value, epsilon=0.1)),
        ]
    )


def evaluate_holdout(df: pd.DataFrame) -> dict:
    """Evaluasi honest pada split temporal 80/20.

    Mengembalikan metrik klasifikasi & regresi pada 20% data terakhir
    (periode yang tidak pernah dilihat saat pelatihan).
    """
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    svc = build_svc(SVC_KERNEL, SVC_C, SVC_CLASS_WEIGHT)
    svc.fit(train_df[FEATURE_COLS], train_df["target_class"])
    y_pred = svc.predict(test_df[FEATURE_COLS])

    acc = accuracy_score(test_df["target_class"], y_pred)
    f1w = f1_score(
        test_df["target_class"], y_pred, average="weighted", zero_division=0
    )

    # Recall kelas hujan pada data uji (kelas minoritas yang paling penting
    # secara operasional bagi UAS).
    rain_true = test_df["target_class"].isin(["Hujan Ringan", "Hujan Lebat"]).values
    rain_pred = np.isin(y_pred, ["Hujan Ringan", "Hujan Lebat"])
    rain_recall = float(
        (rain_true & rain_pred).sum() / rain_true.sum()
    ) if rain_true.sum() else 0.0

    svr_metrics = {}
    for target in REGRESSION_TARGETS:
        model = build_svr(target)
        model.fit(train_df[FEATURE_COLS], train_df[f"target_{target}"])
        preds = model.predict(test_df[FEATURE_COLS])
        svr_metrics[target] = {
            "MAE": round(float(mean_absolute_error(test_df[f"target_{target}"], preds)), 4),
            "RMSE": round(float(np.sqrt(mean_squared_error(test_df[f"target_{target}"], preds))), 4),
        }

    print(f"[EVALUASI HONEST] Split temporal 80/20 -> latih {len(train_df)}, uji {len(test_df)}")
    print(f"[EVALUASI HONEST] SVC accuracy: {acc:.4f} | weighted F1: {f1w:.4f}")
    print(f"[EVALUASI HONEST] Recall kelas hujan pada data uji: {rain_recall:.4f}")
    for target, values in svr_metrics.items():
        print(f"[EVALUASI HONEST] SVR {target}: MAE {values['MAE']} | RMSE {values['RMSE']}")

    return {
        "split_index": split_idx,
        "train_samples": int(len(train_df)),
        "test_samples": int(len(test_df)),
        "svc_metrics": {
            "accuracy": round(float(acc), 4),
            "f1_weighted": round(float(f1w), 4),
            "rain_recall": round(rain_recall, 4),
        },
        "svr_metrics": svr_metrics,
    }


def train_and_save_models() -> dict:
    """Latih SVC + 4 SVR, evaluasi, lalu simpan seluruh artefak model."""
    df = load_dataset()

    if len(df) < MIN_SAMPLES:
        print(f"[SKIP] Data baru terkumpul {len(df)} jam (butuh minimal {MIN_SAMPLES}).")
        return {}

    if df["target_class"].nunique() < 2:
        print("[SKIP] Baru ada satu kelas cuaca. Pelatihan ditunda.")
        return {}

    # ------------------------------------------------------------------
    # 1. Evaluasi honest (split temporal 80/20)
    # ------------------------------------------------------------------
    holdout = evaluate_holdout(df)

    # ------------------------------------------------------------------
    # 2. Pelatihan final pada 100% data historis
    # ------------------------------------------------------------------
    split_idx = int(len(df) * TRAIN_FRACTION)
    train_df = df.iloc[:split_idx].copy()

    min_class_count = int(train_df["target_class"].value_counts().min())
    if min_class_count < MIN_PER_CLASS:
        print(
            f"[SKIP] Kelas minoritas punya {min_class_count} sampel "
            f"(butuh minimal {MIN_PER_CLASS}). Pelatihan ditunda sampai data bertambah."
        )
        return {}

    print()
    print(f"[INFO] Pelatihan final memakai {len(train_df)} sampel ({TRAIN_FRACTION:.0%} data).")
    print("[INFO] Distribusi kelas (data latih):")
    print(train_df["target_class"].value_counts().to_string())

    X_train = train_df[FEATURE_COLS]
    y_train_cls = train_df["target_class"]

    standalone_scaler = StandardScaler()
    standalone_scaler.fit(X_train)

    final_svc = build_svc(SVC_KERNEL, SVC_C, SVC_CLASS_WEIGHT)
    final_svc.fit(X_train, y_train_cls)
    print(f"[INFO] SVC final -> kernel={SVC_KERNEL}, C={SVC_C}, class_weight={SVC_CLASS_WEIGHT}")

    # ------------------------------------------------------------------
    # Regresi numerik: 4 SVR independen
    # ------------------------------------------------------------------
    svr_models = {}
    svr_metrics = {}
    train_bounds = {}

    for target in REGRESSION_TARGETS:
        y_tr = train_df[f"target_{target}"]

        train_bounds[target] = {
            "min": float(y_tr.min()),
            "max": float(y_tr.max()),
        }

        pipe_svr = build_svr(target)
        pipe_svr.fit(X_train, y_tr)
        svr_models[target] = pipe_svr

    # ------------------------------------------------------------------
    # Simpan artefak
    # ------------------------------------------------------------------
    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump(final_svc, SVM_CLASSIFIER_PKL)
    joblib.dump(svr_models, SVM_REGRESSOR_PKL)
    joblib.dump(standalone_scaler, SCALER_PKL)

    meta = {
        "station_id": STATION_ID,
        "data_source": "Visual Crossing Weather API (history)",
        "trained_at_wib": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "train_samples": int(len(train_df)),
        "test_samples": int(len(df) - len(train_df)),
        "features": FEATURE_COLS,
        "classes": list(final_svc.classes_),
        "svc_best_params": {
            "svc__kernel": SVC_KERNEL,
            "svc__C": SVC_C,
            "svc__gamma": "scale",
            "svc__class_weight": SVC_CLASS_WEIGHT,
        },
        "svc_metrics": holdout["svc_metrics"],
        "svr_metrics": holdout["svr_metrics"],
        "holdout_metrics": holdout,
        "train_bounds": train_bounds,
        "train_fraction": TRAIN_FRACTION,
        "train_class_distribution": {
            str(k): int(v) for k, v in y_train_cls.value_counts().items()
        },
    }

    with open(MODEL_META_JSON, "w", encoding="utf-8") as handle:
        json.dump(meta, handle, indent=2, ensure_ascii=False)

    print("[OK] Seluruh artefak model berhasil disimpan di folder models/.")
    return meta


if __name__ == "__main__":
    train_and_save_models()
