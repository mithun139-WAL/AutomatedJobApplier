import os

from app.core.secrets import (
    SecretScanResult,
    get_current_environment,
    validate_environment,
    validate_secret_length,
    generate_secret_key,
    mask_secret,
)


def test_secret_scan_result():
    result = SecretScanResult()
    assert result.is_secure is True

    result.add_violation("Test violation")
    assert result.is_secure is False
    assert len(result.violations) == 1

    result.add_warning("Test warning")
    assert len(result.warnings) == 1

    result.add_missing("DATABASE_URL")
    assert len(result.missing) == 1


def test_get_current_environment():
    env = get_current_environment()
    assert env.value in ["development", "staging", "production", "test"]


def test_generate_secret_key():
    key = generate_secret_key(32)
    assert len(key) == 64  # hex encoding doubles length
    assert isinstance(key, str)


def test_validate_secret_length():
    assert validate_secret_length("TEST_KEY", "short") is False
    assert validate_secret_length("TEST_KEY", "this_is_a_long_enough_key") is True


def test_mask_secret():
    assert mask_secret("mysecretpassword") == "myse****************"
    assert mask_secret("ab") == "****"
    assert mask_secret("abcdefgh", visible_chars=2) == "ab******"
