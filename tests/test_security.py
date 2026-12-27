import pytest
import jwt

from datetime import datetime, timedelta, timezone

from backend.app.security import (
    create_access_token,
    decode_access_token,
    SECRET_KEY,
    ALGORITHM
)

from backend.app.security import (
    hash_password,
    verify_password
)


def test_password_is_hashed():
    password = "WebProbe123!"
    hashed = hash_password(password)

    assert hashed != password


def test_correct_password():
    password = "WebProbe123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_incorrect_password():
    hashed = hash_password("WebProbe123!")

    assert verify_password("WrongPassword", hashed) is False


def test_password_hashes_are_unique():
    password = "WebProbe123!"

    hash1 = hash_password(password)
    hash2 = hash_password(password)

    assert hash1 != hash2


def test_create_access_token():
    token = create_access_token(1)

    assert isinstance(token, str)
    assert len(token.split(".")) == 3


def test_decode_valid_token():
    token = create_access_token(1)

    assert decode_access_token(token) == 1


def test_invalid_token():
    with pytest.raises(jwt.DecodeError):
        decode_access_token("invalid-token")


def test_invalid_signature():
    token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=5)
        },
        "different-test-secret-key-123456789",
        algorithm=ALGORITHM
    )

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_expired_token():
    token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc)
            - timedelta(minutes=1)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)