# Staging billing walkthrough (your HTTP config setup)

**Running only on your laptop with no Stripe?** Use [local-dev.md](local-dev.md) instead. Come back here when you have Stripe test keys or a staging host.

This guide matches your repo layout:

- **`properties.yml`** — HTTP provider to the config service (`merge_local: false`, `fallback_file: values.yml`)
- **`application.yml`** — gitignored; placeholders like `${billing.enabled}` (create via `python prepare_config.py` if missing)
- **Config server** — today returns ~20 keys (SMTP, backup, cron, etc.) and **no billing / Stripe keys yet**

With `merge_local: false`, **only keys present on the config server** are used. Missing keys fall back to app **defaults** (`billing.enabled` → `false`, empty Stripe → checkout off). A local `values.yml` is used **only if the HTTP fetch fails**, not to fill in missing remote keys.

---

## Current state (checked against live config)

| Check | Result |
|--------|--------|
| HTTP config reachable | Yes |
| `billing.enabled` on server | Missing → app treats as **off** |
| `STRIPE_*` on server | Missing → **not configured** |
| `GET /api/billing/providers` | `providers: []` until Stripe keys + `billing.enabled: true` |
| `billing_configured` | `false` until valid `STRIPE_SECRET_KEY` + price IDs |

Run the checker anytime:

```bash
PYTHONPATH=backend .venv/bin/python scripts/check_billing_config.py
```

---

## Path A — Recommended: add keys on the config server

Add the same **flat key names** the app already uses in `application.yml` / `values.yml` templates (`backend/settings.py` `DEFAULT_CONFIG_FILES["values.yml"]`).

Use **[config-server-billing-staging.yaml](config-server-billing-staging.yaml)** as the canonical list. On your config UI/API for app **`rich`**, set (at minimum):

| Key | Staging value (example) |
|-----|-------------------------|
| `billing.enabled` | `true` |
| `billing.enforce_paywall` | `true` |
| `billing.default_provider` | `stripe` |
| `billing.enabled_providers` | `stripe` |
| `billing.trial_days` | `14` |
| `billing.public_url` | `https://<your-staging-host>` (must match browser origin for Checkout return + Portal) |
| `STRIPE_SECRET_KEY` | `sk_test_...` |
| `STRIPE_WEBHOOK_SECRET` | `whsec_...` (from Stripe CLI or Dashboard endpoint) |
| `STRIPE_PRICE_MONTHLY` | `price_...` (test mode) |
| `STRIPE_PRICE_YEARLY` | `price_...` (test mode) |

Entitlements (`entitlements.free.*`, `entitlements.pro.*`, `site.guest_home`) are optional on the server; if omitted, app defaults from `settings.py` apply.

After publishing keys:

1. Wait up to **`refresh_seconds`** (300s in your `properties.yml`) or restart the API to clear cache.
2. Re-run `scripts/check_billing_config.py` — expect `billing_enabled: True`, `billing_configured: True`.
3. Hit `GET https://<staging>/api/config` — `billing_enabled` and `billing_configured` should be true (no secrets in response).
4. Hit `GET https://<staging>/api/billing/providers` — Stripe with `"configured": true`.

---

## Path B — Local laptop staging (secrets not on server)

If you prefer not to put Stripe test secrets on the config server yet:

1. In **`properties.yml`**, set `merge_local: true` (remote still overrides on matching keys).
2. Create gitignored **`values.yml`** from `values.yml.example` (or `python prepare_config.py` once) and fill billing + Stripe test keys locally.
3. Keep `billing.enabled: false` on the server, or omit billing keys — local `values.yml` supplies them when merged.

Revert to `merge_local: false` before production so secrets live only on the server.

---

## Stripe Dashboard (test mode)

| Step | Action |
|------|--------|
| 1 | **Product** — e.g. “Stock Buy Planner Pro” |
| 2 | **Prices** — monthly €1.99, yearly €19.99 (test mode); copy `price_...` IDs |
| 3 | **Customer portal** — Settings → Billing → Customer portal: enable cancel + invoices |
| 4 | **Webhook endpoint** (staging host) — `POST /api/billing/webhook` — events: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted` |

---

## Stripe CLI (if API runs on your machine)

```bash
stripe login
stripe listen --forward-to http://127.0.0.1:8000/api/billing/webhook
# Copy whsec_... into config server as STRIPE_WEBHOOK_SECRET (or values.yml)
```

If the API runs on **`16.171.66.110`** (or similar), either:

- forward CLI to that host’s public URL, or  
- create a **Dashboard** webhook pointing to `https://<staging>/api/billing/webhook` and use that endpoint’s signing secret.

`billing.public_url` must be the **same origin users open in the browser** (not `127.0.0.1` if they use the public IP).

---

## Phase 2 exit test (manual)

1. Sign in on staging → **Pricing** → **Subscribe monthly (Stripe)**.
2. Card `4242 4242 4242 4242` → return URL → `GET /api/auth/me` → `subscription_tier: pro`.
3. Create a **second** budget plan; enable **Notifications** monthly email.
4. **Account → Manage billing** → cancel → after webhook, tier **free** and paywall **402** again.

See also [billing-config.md](billing-config.md) and [release-steps.md](release-steps.md) §2.7.

---

## Troubleshooting

| Symptom | Likely cause |
|---------|----------------|
| Checkout button → “billing not configured” | `billing.enabled` false or missing Stripe secret/prices |
| Providers list empty | `billing.enabled` false or Stripe not in `billing.enabled_providers` |
| Payment works but tier stays free | Webhook URL/secret wrong; check API logs; verify with Stripe CLI `stripe trigger checkout.session.completed` |
| Portal button hidden | No `stripe_customer_id` yet (complete checkout once) or Stripe not configured |
| Wrong return URL after pay | `billing.public_url` does not match site URL |

---

## Security note

`properties.yml` contains **client_id / client_secret** for the config server. Do not commit real secrets; rotate if exposed. Stripe **live** keys belong only on production config profiles, never in the repo.