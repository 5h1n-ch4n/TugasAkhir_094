"""Fixture data untuk pengujian SVM cuaca & PLTS."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PIPELINE_CUACA = Path(__file__).resolve().parents[2] / "pipelines" / "cuaca-simulasi"
PIPELINE_PLTS = Path(__file__).resolve().parents[2] / "pipelines" / "plts-offgrid"


@pytest.fixture(scope="module")
def cuaca_supervised_frame():
    """Dataset per jam hasil preprocess (minimal 150 jam)."""
    os.chdir(PIPELINE_CUACA)
    from generate_data import generate_aws_dataset
    from preprocess import clean_dataframe, resample_hourly_and_features, build_supervised_dataset

    raw_path = PIPELINE_CUACA / "data" / "raw_history_test.csv"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists() or raw_path.stat().st_size < 1000:
        df_raw = generate_aws_dataset(days=14, output_path=str(raw_path))
    else:
        df_raw = pd.read_csv(raw_path)

    clean = clean_dataframe(df_raw)
    hourly = resample_hourly_and_features(clean)
    supervised = build_supervised_dataset(hourly)
    if len(supervised) < 80:
        pytest.skip("Data simulasi cuaca terlalu sedikit untuk uji SVM.")
    return supervised
