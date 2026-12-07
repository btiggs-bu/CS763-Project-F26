# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./secure.db"
    field_encryption_key: str = ""
    jwt_issuer: str = "http://localhost:9000"
    jwt_audience: str = "cs763-api"
    jwt_jwks_url: str = "http://localhost:9000/.well-known/jwks.json"


settings = Settings()
