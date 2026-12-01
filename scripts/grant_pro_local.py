#!/usr/bin/env python3
"""Set subscription_tier on a local SQLite user (no Stripe)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from auth_crypto import encrypt_email  # noqa: E402
from db import get_user_by_encrypted_email, update_user_subscription  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Grant or revoke local Pro tier by email.")
    parser.add_argument("--email", required=True, help="User login email")
    parser.add_argument(
        "--free",
        action="store_true",
        help="Set tier back to free (default: grant pro)",
    )
    args = parser.parse_args()
    email = args.email.strip().lower()
    enc = encrypt_email(email)
    user = get_user_by_encrypted_email(enc)
    if not user:
        print(f"No user found for {email}", file=sys.stderr)
        return 1
    tier = "free" if args.free else "pro"
    update_user_subscription(user["id"], subscription_tier=tier)
    print(f"User id={user['id']} -> subscription_tier={tier}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())