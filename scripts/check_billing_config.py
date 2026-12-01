#!/usr/bin/env python3
"""Report billing readiness from properties.yml + application.yml (no secret values printed)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from billing import billing_configured, list_providers_public  # noqa: E402
from properties import clear_property_cache, load_property_map  # noqa: E402
from properties import PROPERTIES_PATH  # noqa: E402
from settings import CONFIG_PATH, billing_config, billing_enabled, prepare_config_files  # noqa: E402


def _status(key: str, mapping: dict[str, str]) -> str:
    if key not in mapping:
        return "MISSING (app default)"
    value = mapping[key]
    if value == "":
        return "EMPTY"
    if "SECRET" in key or key.endswith("_KEY") and "PRICE" not in key:
        return f"set (len={len(value)})"
    return value


def main() -> int:
    if not CONFIG_PATH.exists():
        prepare_config_files()
        print(f"Created {CONFIG_PATH.name}")

    clear_property_cache()
    mapping = load_property_map()
    provider = PROPERTIES_PATH.exists()

    print("=== Stock Buy Planner — billing config check ===\n")
    print(f"application.yml: {'yes' if CONFIG_PATH.exists() else 'NO'}")
    print(f"properties.yml:  {'yes' if provider else 'NO'}")
    print(f"Property keys loaded: {len(mapping)}\n")

    required = [
        "billing.enabled",
        "billing.public_url",
        "STRIPE_SECRET_KEY",
        "STRIPE_WEBHOOK_SECRET",
        "STRIPE_PRICE_MONTHLY",
        "STRIPE_PRICE_YEARLY",
    ]
    print("--- Config server / property map ---")
    for key in required:
        print(f"  {key}: {_status(key, mapping)}")

    print("\n--- Resolved application ---")
    print(f"  billing_enabled():      {billing_enabled()}")
    print(f"  billing_configured():   {billing_configured()}")
    bc = billing_config()
    print(f"  public_url:             {bc.get('public_url')}")
    print(f"  enabled_providers:      {bc.get('enabled_providers')}")

    providers = list_providers_public()
    print(f"\n  /api/billing/providers: {len(providers)} configured")
    for p in providers:
        print(f"    - {p['id']}: configured={p.get('configured')}")

    ok = billing_enabled() and billing_configured()
    print("\n=== Result ===")
    if ok:
        print("READY for staging checkout (verify webhooks + public_url in browser).")
        return 0
    print("NOT READY — add keys on config server (see docs/config-server-billing-staging.yaml)")
    print("           or use merge_local + values.yml for local staging.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())