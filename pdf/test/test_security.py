import time

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

import security


def credentials(token="token"):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def valid_claims(**overrides):
    now = int(time.time())
    claims = {
        "uid": "user-1",
        "email": "user@example.com",
        "iat": now,
        "auth_time": now,
        "roles": ["viewer"],
        "firebase": {"sign_in_provider": "password"},
    }
    claims.update(overrides)
    return claims


def test_missing_credentials_are_rejected():
    with pytest.raises(HTTPException) as error:
        security.verify_user_token(None)

    assert error.value.status_code == 401


def test_firebase_token_is_normalized_to_authenticated_principal(monkeypatch):
    observed = {}

    def verify(token, **kwargs):
        observed["token"] = token
        observed["kwargs"] = kwargs
        return valid_claims(roles=["contributor", "viewer"])

    monkeypatch.setattr(security.auth, "verify_id_token", verify)

    principal = security.verify_user_token(credentials("firebase-token"))

    assert principal["uid"] == "user-1"
    assert principal["roles"] == frozenset({"contributor", "viewer"})
    assert principal["mfa_verified"] is False
    assert observed == {"token": "firebase-token", "kwargs": {"check_revoked": True}}


def test_expired_authentication_session_is_rejected(monkeypatch):
    monkeypatch.setattr(
        security.auth,
        "verify_id_token",
        lambda token, **kwargs: valid_claims(auth_time=int(time.time()) - security.MAX_SESSION_AGE_SECONDS - 1),
    )

    with pytest.raises(HTTPException) as error:
        security.verify_user_token(credentials())

    assert error.value.status_code == 401
    assert error.value.detail == "Authentication session expired"


def test_privileged_mfa_role_requires_mfa(monkeypatch):
    monkeypatch.setattr(
        security.auth,
        "verify_id_token",
        lambda token, **kwargs: valid_claims(roles=["tenant_admin"]),
    )
    principal = security.verify_user_token(credentials())

    require_admin_mfa = security.require_roles("tenant_admin", require_mfa=True)
    with pytest.raises(HTTPException) as error:
        require_admin_mfa(principal)

    assert error.value.status_code == 403
    assert error.value.detail == "Multi-factor authentication required"


def test_privileged_mfa_role_is_allowed_with_second_factor(monkeypatch):
    monkeypatch.setattr(
        security.auth,
        "verify_id_token",
        lambda token, **kwargs: valid_claims(
            roles=["tenant_admin"],
            firebase={"sign_in_second_factor": "phone"},
        ),
    )
    principal = security.verify_user_token(credentials())

    require_admin_mfa = security.require_roles("tenant_admin", require_mfa=True)

    assert require_admin_mfa(principal)["uid"] == "user-1"


def test_role_dependency_rejects_insufficient_permissions():
    require_contributor = security.require_roles("contributor")

    with pytest.raises(HTTPException) as error:
        require_contributor({"uid": "user-1", "roles": frozenset({"viewer"})})

    assert error.value.status_code == 403
    assert error.value.detail == "Insufficient permissions"
