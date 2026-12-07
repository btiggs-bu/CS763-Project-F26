import base64
import os
from collections.abc import Iterator
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault(
    "FIELD_ENCRYPTION_KEY",
    base64.urlsafe_b64encode(os.urandom(32)).decode(),
)
os.environ.setdefault("DATABASE_URL", "sqlite:///./test-secure.db")
os.environ.setdefault("JWT_ISSUER", "http://localhost:9000")
os.environ.setdefault("JWT_AUDIENCE", "cs763-api")
os.environ.setdefault("JWT_JWKS_URL", "http://localhost:9000/.well-known/jwks.json")

from app.database import Base, get_db
from app.main import app
from app.models import Comment, Post

PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
TEST_ISSUER_URL = os.getenv("TOKEN_ISSUER_URL")


class StaticJwksClient:
    def __init__(self, key: Any):
        self.key = key

    def get_signing_key_from_jwt(self, _: str) -> Any:
        return type("SigningKey", (), {"key": self.key})()


def build_token(
    sub: str = "alice",
    roles: list[str] | None = None,
    **overrides: Any,
) -> str:
    import time

    claims: dict[str, Any] = {
        "iss": os.environ["JWT_ISSUER"],
        "sub": sub,
        "aud": os.environ["JWT_AUDIENCE"],
        "iat": int(time.time()),
        "nbf": int(time.time()) - 1,
        "exp": int(time.time()) + 3600,
        "jti": f"test-{sub}",
        "roles": roles or ["student"],
    }
    claims.update(overrides)
    return jwt.encode(claims, PRIVATE_KEY, algorithm="RS256", headers={"kid": "test-key"})


def provider_token(sub: str, roles: list[str]) -> str:
    if not TEST_ISSUER_URL:
        return build_token(sub, roles)
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen

    body = urlencode({"sub": sub, "roles": ",".join(roles)}).encode()
    request = Request(f"{TEST_ISSUER_URL.rstrip('/')}/token", data=body)
    with urlopen(request, timeout=5) as response:
        return __import__("json").loads(response.read())["access_token"]


@pytest.fixture
def api_context(monkeypatch: pytest.MonkeyPatch) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    if not TEST_ISSUER_URL:
        monkeypatch.setattr(
            "app.security.get_jwks_client",
            lambda: StaticJwksClient(PRIVATE_KEY.public_key()),
        )
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_db() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield client, factory
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(test_engine)
        test_engine.dispose()


def auth(sub: str = "alice", roles: list[str] | None = None) -> dict[str, str]:
    return {"Authorization": f"Bearer {provider_token(sub, roles or ['student'])}"}


@pytest.fixture
def token_helpers() -> dict[str, Any]:
    return {"build_token": build_token, "provider_token": provider_token, "auth": auth}


@pytest.fixture
def orm_types() -> tuple[type[Post], type[Comment]]:
    return Post, Comment
