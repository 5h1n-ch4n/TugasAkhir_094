"""Latih SVC multikelas untuk kondisi operasional PLTS."""

from __future__ import annotations

import json
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from common import CLASS_LABELS, FEATURE_COLS
from config import DATASET_CSV, MODEL_META_JSON, SVM_CLASSIFIER_PKL
from preprocess import build_dataset, load_records

# SVC+RBF tidak layak pada >10k sampel; ambil subset seimbang per kelas.
MAX_SAMPLES_PER_CLASS = 600


def _stratified_subsample(df: pd.DataFrame, max_per_class: int) -> pd.DataFrame:
    parts: list[pd.DataFrame] = []
    for label, group in df.groupby("label"):
        take = min(len(group), max_per_class)
        parts.append(group.sample(n=take, random_state=42))
    out = pd.concat(parts, ignore_index=True)
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True)
    return out.sort_values("timestamp").reset_index(drop=True)


def train_and_save() -> None:
    if not DATASET_CSV.exists():
        build_dataset()
    df = pd.read_csv(DATASET_CSV)
    if len(df) < 200 or df["label"].nunique() < 2:
        print("[INFO] Membangkitkan data simulasi karena dataset belum memadai...")
        from generate_data import generate_plts_records

        generate_plts_records()
        build_dataset()
        df = pd.read_csv(DATASET_CSV)

    raw_rows = len(df)
    df = _stratified_subsample(df, MAX_SAMPLES_PER_CLASS)
    print(f"[INFO] Subsample latih: {len(df)} baris (dari {raw_rows})")

    df["day"] = pd.to_datetime(df["timestamp"], utc=True).dt.floor("D")
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split].copy()
    test_df = df.iloc[split:].copy()

    X_train = train_df[FEATURE_COLS]
    y_train = train_df["label"].astype(int)
    X_test = test_df[FEATURE_COLS]
    y_test = test_df["label"].astype(int)
    groups = train_df["day"]

    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("svc", SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=42)),
    ])
    param_grid = {
        "svc__C": [1.0, 10.0, 50.0],
        "svc__gamma": ["scale", 0.05, 0.2],
    }
    n_groups = max(2, min(5, groups.nunique()))
    cv = GroupKFold(n_splits=n_groups)
    cv_splits = list(cv.split(X_train, y_train, groups))
    grid = GridSearchCV(pipe, param_grid, cv=cv_splits, scoring="f1_macro", n_jobs=-1)
    grid.fit(X_train, y_train)

    model = grid.best_estimator_
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1m = f1_score(y_test, y_pred, average="macro", zero_division=0)

    all_labels = sorted(CLASS_LABELS)
    report = classification_report(
        y_test,
        y_pred,
        labels=all_labels,
        target_names=[CLASS_LABELS[i] for i in all_labels],
        output_dict=True,
        zero_division=0,
    )

    SVM_CLASSIFIER_PKL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, SVM_CLASSIFIER_PKL)

    meta = {
        "trained_at_wib": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "features": FEATURE_COLS,
        "classes": {str(k): v for k, v in CLASS_LABELS.items()},
        "best_params": grid.best_params_,
        "metrics": {"accuracy": round(float(acc), 4), "f1_macro": round(float(f1m), 4)},
        "classification_report": report,
        "note": "Data simulasi — bukan klaim kinerja lapangan.",
        "subsample_per_class": MAX_SAMPLES_PER_CLASS,
        "raw_dataset_rows": raw_rows,
    }
    with MODEL_META_JSON.open("w", encoding="utf-8") as handle:
        json.dump(meta, handle, indent=2, ensure_ascii=False)

    print(f"[METRIK] accuracy={acc:.4f} f1_macro={f1m:.4f}")
    print(f"[OK] Model tersimpan -> {SVM_CLASSIFIER_PKL}")


if __name__ == "__main__":
    train_and_save()