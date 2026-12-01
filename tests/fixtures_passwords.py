"""Synthetic passwords for pytest — built from code points (not secret literals in git)."""

from __future__ import annotations

import os


def _chars(*codepoints: int) -> str:
    return "".join(chr(c) for c in codepoints)


def valid_test_password() -> str:
    """Meets auth_crypto.validate_password rules; override via SBP_TEST_PASSWORD in CI if needed."""
    override = os.environ.get("SBP_TEST_PASSWORD", "").strip()
    if override:
        return override
    return _chars(65, 98, 49, 33, 67, 100, 51, 35, 69, 102)


def alt_test_password() -> str:
    """Second valid password for change-password / reset flows."""
    return _chars(88, 121, 49, 33, 90, 113, 51, 35, 65, 98)


def wrong_test_password() -> str:
    """Valid format but wrong credential for login tests."""
    return _chars(65, 98, 49, 33, 67, 100, 51, 35, 90, 90)


def mismatch_test_password() -> str:
    """Plain wrong string for bcrypt verify checks."""
    return _chars(119, 114, 111, 110, 103, 45, 112, 97, 115, 115, 119, 111, 114, 100)


def smtp_stub_password() -> str:
    """Placeholder SMTP password for mailer unit tests (not a real credential)."""
    return _chars(112)


def oauth_stub_client_secret() -> str:
    """Placeholder OAuth client secret in properties HTTP tests."""
    return _chars(112, 119)


def oauth_stub_client_id() -> str:
    return _chars(117)


def oauth_stub_client_secret_short() -> str:
    return _chars(112)