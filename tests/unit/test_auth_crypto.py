from __future__ import annotations

import pytest

from tests.fixtures_passwords import _chars, mismatch_test_password, valid_test_password

from auth_crypto import (
    decrypt_email,
    emails_match,
    encrypt_email,
    hash_password,
    normalize_email,
    validate_email,
    validate_password,
    verify_password,
)


def test_email_normalize_and_encrypt_roundtrip():
    assert normalize_email("  A@B.COM ") == "a@b.com"
    assert validate_email("User@Example.com") == "user@example.com"
    token = encrypt_email("User@Example.com")
    assert decrypt_email(token) == "user@example.com"
    assert emails_match("user@example.com", token)
    assert not emails_match("other@example.com", token)
    assert not emails_match("x", "not-base64")


def test_invalid_email():
    with pytest.raises(ValueError):
        validate_email("not-an-email")


@pytest.mark.parametrize(
    "password,fragment",
    [
        (_chars(115, 104, 111, 114, 116), "10 characters"),
        (_chars(97, 98, 99, 100, 101, 102, 103, 104, 105, 106), "uppercase"),
        (_chars(65, 66, 67, 68, 69, 70, 71, 72, 73, 74), "lowercase"),
        (_chars(65, 98, 99, 100, 101, 102, 103, 104, 105, 106, 33), "2 numbers"),
        (_chars(65, 98, 49, 33, 99, 100, 101, 102, 103, 104), "2 numbers"),
        (_chars(65, 98, 49, 50, 33, 99, 100, 101, 102, 103, 35), "next to each other"),
        (_chars(65, 98, 49, 33, 67, 100, 51, 101, 102, 103, 104), "2 symbols"),
    ],
)
def test_password_rules(password, fragment):
    with pytest.raises(ValueError, match=fragment):
        validate_password(password)


def test_hash_and_verify():
    password = valid_test_password()
    hashed = hash_password(password)
    assert verify_password(password, hashed)
    assert not verify_password(mismatch_test_password(), hashed)
    assert not verify_password("x", "not-a-hash")
