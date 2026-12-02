"""Blackbox smoke: aplikasi dapat diimpor dan dikompilasi."""

from __future__ import annotations

import compileall
import importlib
import sys

import pytest


def test_dashboard_modules_importable():
    for mod in (
        "app_config",
        "data_service",
        "auth_service",
        "ui_components",
        "pages_dashboard",
        "pages_prediction",
    ):
        m = importlib.import_module(mod)
        assert m is not None


def test_project_compileall(project_root):
    dashboard = project_root / "dashboard"
    ok = compileall.compile_dir(str(dashboard), quiet=1)
    assert ok


def test_streamlit_apptest_login_smoke(project_root):
    """Blackbox UI: halaman login merender tanpa sesi (opsional Streamlit >= 1.32)."""
    st = pytest.importorskip("streamlit")
    if not hasattr(st, "testing"):
        pytest.skip("Streamlit testing API tidak tersedia pada versi ini.")
    from streamlit.testing.v1 import AppTest

    app_path = project_root / "dashboard" / "app.py"
    at = AppTest.from_file(str(app_path))
    at.run(timeout=60)
    assert not at.exception
