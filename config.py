"""Centralised configuration, read from environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"

load_dotenv(BASE_DIR / ".env")

DEV_SECRET_KEY = "dev-only-insecure-secret-key"


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _env_float(name, default):
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return float(default)


class Config:
    APP_ENV = os.environ.get("APP_ENV", "development")
    SECRET_KEY = os.environ.get("SECRET_KEY") or DEV_SECRET_KEY
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or (
        f"sqlite:///{INSTANCE_DIR / 'cyberstead.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    # No model is hardcoded; set BEDROCK_MODEL_ID in the environment.
    BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "")
    AI_CONNECT_TIMEOUT = _env_float("AI_CONNECT_TIMEOUT", 3)
    AI_READ_TIMEOUT = _env_float("AI_READ_TIMEOUT", 20)
    RINGMASTER_READ_TIMEOUT = _env_float("RINGMASTER_READ_TIMEOUT", 60)
    AI_ENABLED = _env_bool("AI_ENABLED", True)

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    __test__ = False  # not a pytest test class
    TESTING = True
    APP_ENV = "testing"
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    AI_ENABLED = False
    BEDROCK_MODEL_ID = "test-model"
