
import time
import uuid
from types import SimpleNamespace

import jwt
import pytest

from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException

from app.core import security
from app.core.security import AuthenticatedUser, verify_access_token
from app.core.config import settings
from jwt.exceptions import PyJWKClientConnectionError


# ============================================================
# Test signing keys
# ============================================================

# Generate an isolated ES256 test key pair.
# These keys are never used in production.

PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
PUBLIC_KEY = PRIVATE_KEY.public_key()

TEST_KID = "researchiq-test-key"
TEST_ISSUER = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1"
TEST_AUDIENCE = "authenticated"


# ============================================================
# Mock JWKS client
# ============================================================

class MockSigningKey:
    def __init__(self, key):
        self.key = key


class MockJWKSClient:
    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        return MockSigningKey(self.public_key)


def configure_mock_jwks(monkeypatch, public_key=PUBLIC_KEY):
    """Replace external JWKS retrieval with a local test key."""

    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: MockJWKSClient(public_key),
    )


# ============================================================
# JWT factory
# ============================================================

def create_token(
    payload_override=None,
    private_key=PRIVATE_KEY,
    algorithm="ES256",
    headers=None,
):
    now = int(time.time())

    payload = {
        "sub": str(uuid.uuid4()),
        "email": "testuser@example.com",
        "aud": TEST_AUDIENCE,
        "iss": TEST_ISSUER,
        "exp": now + 3600,
        "iat": now,
    }

    if payload_override:
        payload.update(payload_override)

    token_headers = {"kid": TEST_KID, "typ": "JWT"}

    if headers:
        token_headers.update(headers)

    return jwt.encode(
        payload,
        private_key,
        algorithm=algorithm,
        headers=token_headers,
    )


# ============================================================
# Unit tests: verify_access_token
# ============================================================

def test_valid_es256_token_succeeds(monkeypatch):
    configure_mock_jwks(monkeypatch)

    user_uuid = uuid.uuid4()
    email = "researcher@example.com"

    token = create_token({
        "sub": str(user_uuid),
        "email": email,
    })

    user = verify_access_token(token)

    assert isinstance(user, AuthenticatedUser)
    assert user.id == user_uuid
    assert user.email == email


def test_invalid_signature_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    wrong_private_key = ec.generate_private_key(ec.SECP256R1())

    token = create_token(private_key=wrong_private_key)

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_tampered_payload_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token()
    parts = token.split(".")

    tampered_token = (
        f"{parts[0]}.eyJhZG1pbiI6dHJ1ZX0.{parts[2]}"
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(tampered_token)

    assert exc_info.value.status_code == 401


def test_alg_none_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    payload = {
        "sub": str(uuid.uuid4()),
        "aud": TEST_AUDIENCE,
        "iss": TEST_ISSUER,
        "exp": int(time.time()) + 3600,
    }

    token = jwt.encode(
        payload,
        key="",
        algorithm="none",
        headers={"kid": TEST_KID},
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_hs256_token_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "aud": TEST_AUDIENCE,
            "iss": TEST_ISSUER,
            "exp": int(time.time()) + 3600,
        },
        "test-secret-that-is-not-used-in-production",
        algorithm="HS256",
        headers={"kid": TEST_KID},
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_expired_token_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "exp": int(time.time()) - 300,
    })

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_wrong_issuer_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "iss": "https://malicious-tenant.supabase.co/auth/v1",
    })

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_wrong_audience_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "aud": "public",
    })

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_missing_subject_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "sub": None,
    })

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_malformed_subject_uuid_rejected(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "sub": "not-a-valid-uuid",
    })

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 401


def test_missing_email_returns_none(monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token({
        "email": None,
    })

    user = verify_access_token(token)

    assert user.email is None


@pytest.mark.parametrize(
    "bad_token",
    [
        "garbage",
        "header.only",
        "a.b.c.d",
        "",
    ],
)
def test_malformed_token_rejected(monkeypatch, bad_token):
    configure_mock_jwks(monkeypatch)

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(bad_token)

    assert exc_info.value.status_code == 401


# ============================================================
# JWKS failure tests
# ============================================================

def test_jwks_connection_failure_returns_503(monkeypatch):

    class FailingJWKSClient:
        def get_signing_key_from_jwt(self, token):
            raise PyJWKClientConnectionError(
                "Simulated JWKS connection failure"
            )

    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: FailingJWKSClient(),
    )

    token = create_token()

    with pytest.raises(HTTPException) as exc_info:
        verify_access_token(token)

    assert exc_info.value.status_code == 503


# ============================================================
# Integration tests: protected user endpoint
# ============================================================

def test_valid_token_authenticates_and_resolves_db_user(
    client,
    monkeypatch,
):
    configure_mock_jwks(monkeypatch)

    test_uuid = uuid.uuid4()
    test_email = "es256_verified@example.com"

    token = create_token({
        "sub": str(test_uuid),
        "email": test_email,
    })

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == test_email
    assert data["supabase_user_id"] == str(test_uuid)
    assert isinstance(data["id"], int)


def test_missing_email_returns_400(client, monkeypatch):
    configure_mock_jwks(monkeypatch)

    test_uuid = uuid.uuid4()

    token = create_token({
        "sub": str(test_uuid),
        "email": None,
    })

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400


def test_missing_authorization_returns_401(client):

    response = client.get("/api/v1/users/me")

    assert response.status_code == 401


def test_invalid_token_returns_401(client, monkeypatch):
    configure_mock_jwks(monkeypatch)

    token = create_token(
        private_key=ec.generate_private_key(ec.SECP256R1())
    )

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_jwks_failure_returns_503(client, monkeypatch):

    class FailingJWKSClient:
        def get_signing_key_from_jwt(self, token):
            raise PyJWKClientConnectionError(
                "Simulated network failure"
            )

    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: FailingJWKSClient(),
    )

    token = create_token()

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 503
