from pathlib import Path

from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from functools import lru_cache

_PLACEHOLDER_SECRETS = {
    "your-secret-key-change-this",
    "change-this",
    "changeme",
    "secret",
}

class Settings(BaseSettings):
    # MongoDB
    MONGODB_URL: str = Field(default="mongodb://localhost:27017", validation_alias="MONGO_URI")
    DATABASE_NAME: str = Field(default="car_dealership", validation_alias="MONGO_DB_NAME")

    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Super Admin
    SUPER_ADMIN_EMAIL: str
    SUPER_ADMIN_PASSWORD: str

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    ENVIRONMENT: str = "development"  # Set to "production" in .env to disable /docs and /redoc

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_must_not_be_placeholder(cls, v: str) -> str:
        if v.lower() in _PLACEHOLDER_SECRETS or len(v) < 32:
            raise ValueError(
                "SECRET_KEY is insecure. Set a strong random value in .env "
                "(e.g. run: python -c \"import secrets; print(secrets.token_hex(32))\")"
            )
        return v

    @field_validator("SUPER_ADMIN_PASSWORD")
    @classmethod
    def admin_password_must_not_be_default(cls, v: str) -> str:
        if v.lower() in {"admin123", "admin", "password", "123456", "changeme"}:
            raise ValueError(
                "SUPER_ADMIN_PASSWORD is set to a well-known default. "
                "Set a strong password in .env"
            )
        return v

    class Config:
        env_file = Path(__file__).parent.parent.parent / ".env"
        extra = "ignore"

@lru_cache()
def get_settings():
    return Settings()
