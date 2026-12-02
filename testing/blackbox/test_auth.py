"""Blackbox: autentikasi lokal (input/output tanpa detail implementasi hash)."""

from __future__ import annotations

import auth_service
from auth_service import AuthService, FirebaseAuthClient


def test_sign_up_and_sign_in_success(isolated_local_auth_db):
    svc = AuthService(client=FirebaseAuthClient(api_key=""))
    ok, msg, user = svc.sign_up("uji@undip.test", "Abc12345", "Abc12345")
    assert ok, msg
    assert user["email"] == "uji@undip.test"

    ok2, msg2, user2 = svc.sign_in("uji@undip.test", "Abc12345")
    assert ok2, msg2
    assert user2["display_name"]


def test_sign_in_wrong_password(isolated_local_auth_db):
    svc = AuthService(client=FirebaseAuthClient(api_key=""))
    svc.sign_up("dua@undip.test", "Abc12345", "Abc12345")
    ok, msg, _ = svc.sign_in("dua@undip.test", "salah")
    assert not ok
    assert msg


def test_password_validation_blackbox():
    err = auth_service.validate_password_strength("123")
    assert err is not None
    assert auth_service.validate_password_strength("Valid1") is None
