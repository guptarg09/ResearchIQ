
from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import jwt
from jwt import PyJWKClient
from jwt.exceptions import (
    ExpiredSignatureError,
    InvalidAudienceError,
    InvalidIssuerError,
    InvalidTokenError,
    PyJWKClientConnectionError,
    PyJWKClientError,
)

from fastapi import HTTPException, status

from app.core.config import settings


@dataclass(frozen=True)
class AuthenticatedUser:
    """Identity extracted from a verified Supabase access token."""

    id: UUID
    email: str | None


@lru_cache(maxsize=1)
def get_jwks_client() -> PyJWKClient:
    """
    Create one JWKS client and reuse it.

    PyJWKClient caches the JWKS response and signing keys,
    avoiding a network request for every authenticated request.
    """
    jwks_url = (
        f"{settings.SUPABASE_URL.rstrip('/')}"
        "/auth/v1/.well-known/jwks.json"
    )

    return PyJWKClient(
        jwks_url,
        cache_jwk_set=True,
        lifespan=300,
        cache_keys=True,
    )


def verify_access_token(token: str) -> AuthenticatedUser:
    """
    Verify a Supabase ES256 access token using its public JWKS key.

    Validates:
    - JWT signature
    - ES256 algorithm
    - Expiration
    - Issuer
    - Audience
    - Required claims
    - Subject UUID
    """

    if not token or not isinstance(token, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication token",
        )

    expected_issuer = (
        f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1"
    )

    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token)

        payload = jwt.decode(
            token,
            key=signing_key.key,
            algorithms=["ES256"],
            audience="authenticated",
            issuer=expected_issuer,
            options={
                "require": ["exp", "iss", "aud", "sub"],
            },
            leeway=60,
        )

    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )

    except InvalidIssuerError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token issuer",
        )

    except InvalidAudienceError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token audience",
        )

    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to retrieve Supabase signing keys",
        )

    except PyJWKClientError:
        # Key not found for the token's kid — the token is invalid or from
        # a different project, not a JWKS connectivity failure.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
        )

    subject = payload.get("sub")

    if not isinstance(subject, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    try:
        user_uuid = UUID(subject)
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID in authentication token",
        )

    email = payload.get("email")

    return AuthenticatedUser(
        id=user_uuid,
        email=email if isinstance(email, str) and email.strip() else None,
    )

