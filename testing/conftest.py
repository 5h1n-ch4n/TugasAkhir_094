"""Konfigurasi pytest untuk seluruh folder testing."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

TESTING_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTING_DIR.parent
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
PIPELINE_CUACA = PROJECT_ROOT / "pipelines" / "cuaca-simulasi"
PIPELINE_PLTS = PROJECT_ROOT / "pipelines" / "plts-offgrid"

for path in (DASHBOARD_DIR, PIPELINE_CUACA, PIPELINE_PLTS):
    s = str(path)
    if s not in sys.path:
        sys.path.append(s)


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture
def isolated_local_auth_db(tmp_path, monkeypatch):
    """Auth lokal pada berkas sementara (blackbox, tanpa Firebase)."""
    db_path = tmp_path / "auth_db.json"
    monkeypatch.setenv("KANDANG_MONITOR_LOCAL_AUTH", str(db_path))
    import app_config
    import auth_service

    monkeypatch.setattr(app_config, "LOCAL_AUTH_DB", db_path)
    monkeypatch.setattr(auth_service, "LOCAL_AUTH_DB", db_path, raising=False)
    yield db_path
    if db_path.exists():
        db_path.unlink(missing_ok=True)
