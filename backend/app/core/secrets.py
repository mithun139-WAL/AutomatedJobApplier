"""
Secrets management and environment validation.

Ensures no hardcoded secrets, default passwords, or development credentials
are used in staging/production environments.

Usage:
    from app.core.secrets import validate_environment, Environment
    env = validate_environment()
    if env == Environment.PRODUCTION:
        # production-only code
"""

from __future__ import annotations

import os
import re
import sys
from enum import Enum
from typing import Any


class Environment(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


SENSITIVE_PATTERNS = [
    r"secret",
    r"password",
    r"token",
    r"api_key",
    r"apikey",
    r"private_key",
    r"secret_key",
    r"access_key",
    r"auth_token",
    r"db_url",
    r"database_url",
    r"connection_string",
]

KNOWN_DEV_CREDENTIALS = [
    "CHANGE-ME",
    "changeme",
    "secret",
    "password",
    "password123",
    "admin",
    "minioadmin",
    "minioadmin0",
    "postgres",
    "root",
    "test",
    "test123",
]


class SecretScanResult:
    def __init__(self) -> None:
        self.violations: list[str] = []
        self.warnings: list[str] = []
        self.missing: list[str] = []

    @property
    def is_secure(self) -> bool:
        return len(self.violations) == 0

    def add_violation(self, message: str) -> None:
        self.violations.append(message)

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)

    def add_missing(self, key: str) -> None:
        self.missing.append(key)


def get_current_environment() -> Environment:
    env_name = os.getenv("ENVIRONMENT", "development").lower()
    for env in Environment:
        if env.value == env_name:
            return env
    return Environment.DEVELOPMENT


def check_hardcoded_secrets(source: str = ".env") -> SecretScanResult:
    result = SecretScanResult()

    if source == ".env":
        env_file = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
        if os.path.exists(env_file):
            with open(env_file) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip("\"'")

                    if any(cred in value.lower() for cred in KNOWN_DEV_CREDENTIALS):
                        if key not in ["ENVIRONMENT", "DEBUG"]:
                            result.add_warning(
                                f"{key} contains a known default/development credential"
                            )

    return result


def validate_environment() -> SecretScanResult:
    result = SecretScanResult()
    env = get_current_environment()

    required_vars = {
        Environment.DEVELOPMENT: [
            "DATABASE_URL",
        ],
        Environment.STAGING: [
            "DATABASE_URL",
            "SECRET_KEY",
            "SENTRY_DSN",
        ],
        Environment.PRODUCTION: [
            "DATABASE_URL",
            "SECRET_KEY",
            "SENTRY_DSN",
            "REDIS_URL",
        ],
    }

    for var in required_vars.get(env, []):
        value = os.getenv(var)
        if not value:
            result.add_missing(var)

    if env in (Environment.STAGING, Environment.PRODUCTION):
        secret_key = os.getenv("SECRET_KEY", "")
        if not secret_key or secret_key.startswith("CHANGE-ME"):
            result.add_violation(
                "SECRET_KEY must be set to a secure random value in production"
            )
        if len(secret_key) < 32:
            result.add_violation("SECRET_KEY must be at least 32 characters long")

        if env == Environment.PRODUCTION:
            debug = os.getenv("DEBUG", "false").lower()
            if debug in ("true", "1"):
                result.add_violation("DEBUG must be False in production")

            allowed_origins = os.getenv("ALLOWED_ORIGINS", "")
            if not allowed_origins or "localhost" in allowed_origins:
                result.add_warning(
                    "ALLOWED_ORIGINS should not contain localhost in production"
                )

    return result


def validate_secret_length(key: str, value: str, min_length: int = 16) -> bool:
    if len(value) < min_length:
        print(
            f"WARNING: {key} is too short ({len(value)} chars). "
            f"Minimum recommended: {min_length}",
            file=sys.stderr,
        )
        return False
    return True


def generate_secret_key(length: int = 32) -> str:
    import secrets

    return secrets.token_hex(length)


def mask_secret(value: str, visible_chars: int = 4) -> str:
    if len(value) <= visible_chars:
        return "****"
    return value[:visible_chars] + "*" * (len(value) - visible_chars)


_env_validated = False


def ensure_environment_validated() -> None:
    global _env_validated
    if _env_validated:
        return
    _env_validated = True

    result = validate_environment()
    for missing in result.missing:
        print(f"MISSING: Environment variable {missing} is not set", file=sys.stderr)
    for violation in result.violations:
        print(f"VIOLATION: {violation}", file=sys.stderr)
        if get_current_environment() == Environment.PRODUCTION:
            sys.exit(1)
    for warning in result.warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
