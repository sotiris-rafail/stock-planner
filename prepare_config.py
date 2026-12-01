#!/usr/bin/env python3
"""Create or upgrade application.yml, properties.yml, and values.yml."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from settings import CONFIG_PATH, DEFAULT_CONFIG_FILES, prepare_config_files  # noqa: E402

BILLING_MARKER = "billing:\n  enabled:"


def upgrade_application_yml() -> bool:
    """Append billing/site/stripe blocks when application.yml predates Pro billing."""
    if not CONFIG_PATH.exists():
        prepare_config_files()
        return True
    text = CONFIG_PATH.read_text(encoding="utf-8")
    if BILLING_MARKER.split()[0] in text and "entitlements:" in text:
        return False
    template = DEFAULT_CONFIG_FILES["application.yml"]
    start = template.find("\nbilling:")
    if start < 0:
        return False
    tail = template[start:].lstrip("\n")
    if not text.endswith("\n"):
        text += "\n"
    CONFIG_PATH.write_text(text + "\n" + tail, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create application.yml, properties.yml, and values.yml with dummy defaults."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing .yml files (destroys local SMTP and secret edits).",
    )
    parser.add_argument(
        "--upgrade-billing",
        action="store_true",
        help="Append billing/entitlements/stripe blocks to application.yml if missing.",
    )
    args = parser.parse_args()
    if args.upgrade_billing:
        if upgrade_application_yml():
            print(f"Updated {CONFIG_PATH.name} with billing blocks.")
        else:
            print(f"{CONFIG_PATH.name} already includes billing sections.")
        return 0
    created = prepare_config_files(overwrite=args.force)
    if created:
        for path in created:
            print(f"Created {path.name}")
    else:
        print("Config files already exist. Use --force to replace them with dummy defaults.")
        print("Use --upgrade-billing to append billing sections to application.yml.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())