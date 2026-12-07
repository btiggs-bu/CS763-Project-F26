# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

import base64
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated
from urllib.error import URLError

import jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWKClientError

from app.config import settings

ALLOWED_ALGORITHMS = ("RS256", "ES256")
ALLOWED_ROLES = frozenset({"admin", "faculty_instructor", "student"})
MODERATOR_ROLES = frozenset({"admin", "faculty_instructor"})
bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    sub: str
    roles: frozenset[str]

    @property
    def is_moderator(self) -> bool:
        return bool(self.roles & MODERATOR_ROLES)

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles


@lru_cache(maxsize=1)
def get_jwks_client() -> PyJWKClient:
    return PyJWKClient(settings.jwt_jwks_url, cache_keys=True, timeout=3)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def current_principal(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()
    token = credentials.credentials
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") not in ALLOWED_ALGORITHMS or not header.get("kid"):
            raise unauthorized()
        signing_key = get_jwks_client().get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=list(ALLOWED_ALGORITHMS),
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={
                "require": ["iss", "sub", "aud", "iat", "nbf", "exp", "jti", "roles"],
            },
        )
    except (PyJWKClientConnectionError, URLError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Token verification keys are temporarily unavailable",
        ) from exc
    except (jwt.PyJWTError, PyJWKClientError, ValueError, TypeError) as exc:
        raise unauthorized() from exc

    subject = claims.get("sub")
    roles = claims.get("roles")
    if (
        not isinstance(subject, str)
        or not subject.strip()
        or not isinstance(roles, list)
        or any(not isinstance(role, str) for role in roles)
    ):
        raise unauthorized()
    return Principal(
        sub=subject,
        roles=frozenset(role for role in roles if role in ALLOWED_ROLES),
    )


def _encryption_key() -> bytes:
    encoded = settings.field_encryption_key
    try:
        key = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
    except (ValueError, TypeError) as exc:
        raise RuntimeError("FIELD_ENCRYPTION_KEY must be URL-safe base64") from exc
    if len(key) != 32:
        raise RuntimeError("FIELD_ENCRYPTION_KEY must decode to exactly 32 bytes")
    return key


def validate_encryption_key() -> None:
    _encryption_key()


def encrypt_moderation_note(note: str) -> str:
    nonce = os.urandom(12)
    ciphertext = AESGCM(_encryption_key()).encrypt(
        nonce,
        note.encode("utf-8"),
        b"moderation-note:v1",
    )
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_moderation_note(encrypted: str) -> str:
    raw = base64.urlsafe_b64decode(encrypted.encode("ascii"))
    if len(raw) < 29:
        raise ValueError("Stored moderation note has an invalid encrypted value")
    return AESGCM(_encryption_key()).decrypt(
        raw[:12],
        raw[12:],
        b"moderation-note:v1",
    ).decode("utf-8")
