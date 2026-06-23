import uuid

from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_email_verification_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    hashed = hash_password("test_password")
    assert hashed != "test_password"
    assert verify_password("test_password", hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_create_and_decode_access_token():
    user_id = uuid.uuid4()
    token = create_access_token(subject=str(user_id))
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == str(user_id)
    assert "exp" in payload
    assert "iat" in payload


def test_create_and_decode_refresh_token():
    user_id = uuid.uuid4()
    token = create_refresh_token(subject=str(user_id))
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "refresh"


def test_create_and_decode_email_verification_token():
    user_id = uuid.uuid4()
    token = create_email_verification_token(subject=str(user_id))
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "email_verification"


def test_decode_invalid_token():
    payload = decode_token("invalid_token_here")
    assert payload is None
