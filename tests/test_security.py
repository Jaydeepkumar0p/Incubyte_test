"""Password hashing and JWT behaviour (no database needed)."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from src import config
from src.services.auth import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


# ---- passwords ---------------------------------------------------------
def test_hash_is_not_plaintext_and_is_salted():
    first, second = hash_password("secret-pass-1"), hash_password("secret-pass-1")
    assert "secret-pass-1" not in first
    assert first != second  # unique salt per hash


def test_verify_password_accepts_correct_and_rejects_wrong():
    stored = hash_password("secret-pass-1")
    assert verify_password("secret-pass-1", stored) is True
    assert verify_password("secret-pass-2", stored) is False


@pytest.mark.parametrize("garbage", ["", "plaintext", "scrypt$1$2", "a$b$c$d$e$f"])
def test_verify_password_handles_malformed_hash(garbage):
    assert verify_password("anything", garbage) is False


# ---- tokens ------------------------------------------------------------
def test_token_round_trip_carries_subject():
    token = create_access_token("64b7f0c2a1b2c3d4e5f60718")
    claims = decode_token(token)
    assert claims["sub"] == "64b7f0c2a1b2c3d4e5f60718"
    assert claims["iss"] == config.JWT_ISSUER
    assert claims["exp"] > claims["iat"]


def _forge(**overrides):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": "abc",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": config.JWT_ISSUER,
    }
    claims.update(overrides)
    return claims


def test_expired_token_is_rejected():
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode(_forge(exp=past), config.SECRET_KEY, algorithm="HS256")
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_token(token)


def test_token_signed_with_other_key_is_rejected():
    token = jwt.encode(_forge(), "x" * 48, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token)


def test_tampered_token_is_rejected():
    token = create_access_token("abc")
    head, payload, sig = token.split(".")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(f"{head}.{payload}x.{sig}")


def test_alg_none_token_is_rejected():
    token = jwt.encode(_forge(), key=None, algorithm="none")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token)


def test_token_without_expiry_is_rejected():
    claims = _forge()
    del claims["exp"]
    token = jwt.encode(claims, config.SECRET_KEY, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token)


def test_token_with_wrong_issuer_is_rejected():
    token = jwt.encode(_forge(iss="someone-else"), config.SECRET_KEY, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token)
