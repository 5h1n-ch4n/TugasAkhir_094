"""Bangun dataset berfitur dari record mentah."""

from __future__ import annotations

import pandas as pd

from config import DATASET_CSV, RAW_CSV
from features import build_feature_rows


def load_records(path=None) -> pd.DataFrame:
    path = path or RAW_CSV
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return df


def build_dataset(records: pd.DataFrame | None = None) -> pd.DataFrame:
    records = records if records is not None else load_records()
    feat_df = build_feature_rows(records)
    feat_df.to_csv(DATASET_CSV, index=False)
    print(f"[OK] Dataset fitur: {len(feat_df)} baris -> {DATASET_CSV}")
    return feat_df


if __name__ == "__main__":
    build_dataset()
