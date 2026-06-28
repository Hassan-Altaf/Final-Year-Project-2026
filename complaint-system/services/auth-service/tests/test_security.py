from datetime import timedelta

import pytest

from auth_service.core.security import (
    ACCESS,
    create_access_token,
    decode,
    hash_password,
    verify_password,
)
from cs_common.security import TokenError, create_token, decode_token


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("S3cret!pass")
    assert hashed != "S3cret!pass"
    assert verify_password("S3cret!pass", hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_roundtrip() -> None:
    token = create_access_token(user_id=42, role="ADMIN", org_id=None)
    payload = decode(token)
    assert payload["sub"] == "42"
    assert payload["type"] == ACCESS
    assert payload["role"] == "ADMIN"


def test_expired_token_raises() -> None:
    token, _ = create_token(
        subject=1,
        secret="test-secret",
        expires_in=timedelta(seconds=-1),
        token_type="access",
    )
    with pytest.raises(TokenError):
        decode_token(token, "test-secret")


def test_tampered_token_raises() -> None:
    token, _ = create_token(
        subject=1, secret="secret-a", expires_in=timedelta(minutes=5), token_type="access"
    )
    with pytest.raises(TokenError):
        decode_token(token, "different-secret")
