
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.security import AuthenticatedUser
from app.modules.users.models import User
from app.modules.users.service import get_or_create_user


def test_get_me_without_token_returns_401(client):
    """
    Accessing a protected endpoint without an Authorization header
    must be rejected with 401.
    """
    response = client.get("/api/v1/users/me")

    assert response.status_code == 401
    assert "detail" in response.json()


def test_get_me_with_invalid_token_returns_401(client, monkeypatch):
    """
    Accessing with an invalid token must be safely rejected with 401.
    """
    from app.api import dependencies
    from fastapi import HTTPException

    def mock_verify_access_token(token):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer bad-token"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid authentication token"


def test_valid_supabase_identity_resolves_to_local_user(
    db_session,
    mock_supabase_user,
):
    """
    Verify that get_or_create_user provisions a local User model
    with an integer ID.
    """
    user = get_or_create_user(
        db=db_session,
        supabase_user_id=str(mock_supabase_user.id),
        email=mock_supabase_user.email,
    )

    assert user.id is not None
    assert isinstance(user.id, int)
    assert user.supabase_user_id == mock_supabase_user.id
    assert user.email == mock_supabase_user.email


def test_get_me_with_valid_token_returns_user_response(
    client,
    monkeypatch,
    mock_supabase_user,
):
    """
    GET /api/v1/users/me with a valid token resolves the user
    and returns the UserResponse schema.
    """
    from app.api import dependencies

    authenticated_user = AuthenticatedUser(
        id=mock_supabase_user.id,
        email=mock_supabase_user.email,
    )

    def mock_verify_access_token(token):
        return authenticated_user

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer mock-valid-token"},
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["id"], int)
    assert data["email"] == mock_supabase_user.email
    assert data["supabase_user_id"] == str(mock_supabase_user.id)
    assert "created_at" in data


def test_repeated_resolution_does_not_create_duplicate_user(
    client,
    monkeypatch,
    mock_supabase_user,
    db_session,
):
    """
    Calling /me multiple times for the same Supabase user
    must be idempotent and reuse the same local ID.
    """
    from app.api import dependencies

    authenticated_user = AuthenticatedUser(
        id=mock_supabase_user.id,
        email=mock_supabase_user.email,
    )

    def mock_verify_access_token(token):
        return authenticated_user

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    headers = {"Authorization": "Bearer mock-valid-token"}

    response1 = client.get(
        "/api/v1/users/me",
        headers=headers,
    )

    assert response1.status_code == 200
    user_id_1 = response1.json()["id"]

    response2 = client.get(
        "/api/v1/users/me",
        headers=headers,
    )

    assert response2.status_code == 200
    user_id_2 = response2.json()["id"]

    assert user_id_1 == user_id_2

    # Verify database count directly.
    count = db_session.scalar(
        select(func.count()).select_from(User)
    )

    assert count == 1


def test_db_provisioning_error_handled_safely(
    client,
    monkeypatch,
    mock_supabase_user,
):
    """
    Database or provisioning failures must return 500
    without leaking stack traces or sensitive internals.
    """
    from app.api import dependencies

    authenticated_user = AuthenticatedUser(
        id=mock_supabase_user.id,
        email=mock_supabase_user.email,
    )

    def mock_verify_access_token(token):
        return authenticated_user

    def mock_failing_get_or_create_user(
        db,
        supabase_user_id,
        email,
    ):
        raise RuntimeError(
            "Database connection string: "
            "postgresql://admin:supersecret@db/prod"
        )

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    monkeypatch.setattr(
        dependencies,
        "get_or_create_user",
        mock_failing_get_or_create_user,
    )

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer mock-valid-token"},
    )

    assert response.status_code == 500

    detail = response.json()["detail"]

    assert detail == "Failed to resolve local user account"
    assert "supersecret" not in response.text
    assert "Traceback" not in response.text


def test_user_without_email_rejected_safely(client, monkeypatch):
    """
    An authenticated user without an email must be rejected
    with 400 Bad Request.
    """
    from app.api import dependencies

    user_without_email = AuthenticatedUser(
        id=uuid.uuid4(),
        email=None,
    )

    def mock_verify_access_token(token):
        return user_without_email

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )

    response = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer mock-valid-token"},
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "Authenticated user must have an associated email address"
    )


def test_get_or_create_user_handles_concurrent_integrity_error(
    db_session,
):
    """
    Simulate a race condition where a concurrent request creates
    the user while this request attempts to commit.

    Verify that get_or_create_user catches IntegrityError and
    successfully returns the existing user.
    """
    test_uuid = str(uuid.uuid4())
    test_email = "concurrent_user@example.com"

    # Pre-create the user to simulate the winner of the race condition.
    existing = User(
        supabase_user_id=uuid.UUID(test_uuid),
        email=test_email,
    )

    db_session.add(existing)
    db_session.commit()
    db_session.refresh(existing)

    # Patch commit to simulate a concurrent integrity failure.
    original_commit = db_session.commit
    committed_once = False

    def mock_commit():
        nonlocal committed_once

        if not committed_once:
            committed_once = True
            raise IntegrityError(
                "mock statement",
                "mock params",
                "mock orig",
            )

        return original_commit()

    with patch.object(
        db_session,
        "commit",
        side_effect=mock_commit,
    ):
        resolved_user = get_or_create_user(
            db=db_session,
            supabase_user_id=test_uuid,
            email=test_email,
        )

    assert resolved_user is not None
    assert resolved_user.id == existing.id
    assert resolved_user.email == test_email
