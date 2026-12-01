# Local development (no Stripe)

You can run the app locally **without** a Stripe account or test keys. Billing UI will show “not configured”; checkout and Customer Portal stay off until you add Stripe later.

---

## Recommended: file config on your laptop

Use **`values.yml`** (gitignored) instead of the remote config server while developing locally.

### 1. `properties.yml` uses file mode

The repo is set up for laptop dev with:

```yaml
provider:
  type: file
  file: values.yml
```

To use the HTTP config server again, swap in the commented block in `properties.yml` (see [properties.local.example.yml](../properties.local.example.yml)).

### 2. Create `values.yml`

```bash
cp values.yml.example values.yml
```

Edit `values.yml` — **no Stripe required** for either mode below.

### Mode A — Build features; all limits unlocked

Good when you do not care about Free vs Pro yet:

```yaml
billing.enabled: false
billing.enforce_paywall: false
billing.public_url: http://127.0.0.1:8000
```

- API behaves like **Pro limits** for everyone (`paywall_enabled()` is off).
- Account still shows **Free** unless you grant Pro in the DB (optional).

### Mode B — Test real Free / Pro behavior without payments

Keep the paywall; flip tier in the database:

```yaml
billing.enabled: false
billing.enforce_paywall: true
billing.public_url: http://127.0.0.1:8000
```

Grant Pro to your test user (see script below). Pricing → upgrade will still say billing is not configured — that is expected.

### 3. Ensure `application.yml` includes billing blocks

If the file was created before Pro billing, it may end at `backup:` with no `billing:` section — then `enforce_paywall` stays **true** even when `values.yml` says `false`.

Merge the tail of [application.yml.example](../application.yml.example) (`billing:` through `paypal:`) into your `application.yml`, or recreate from the template and keep your secret edits.

`prepare_config.py` only creates the file when it is missing; it does not auto-upgrade an old file.

### 4. Run and verify

```bash
# from repo root, with venv
PYTHONPATH=backend .venv/bin/uvicorn main:app --reload --app-dir backend
```

```bash
PYTHONPATH=backend .venv/bin/python scripts/check_billing_config.py
# Expect NOT READY — fine without Stripe
```

Open `http://127.0.0.1:8000` → sign in → use Plan, Budget, Track as usual.

---

## Keep HTTP config but work offline-ish

If you prefer to keep the HTTP provider:

```yaml
merge_local: true
fallback_file: values.yml
```

Put **only local overrides** in `values.yml` (e.g. `billing.enforce_paywall: false`). Remote keys still override when the server sends the same key.

With `merge_local: false` (current setting), missing billing keys on the server already mean **`billing.enabled` false** — you are in the same state as Mode A defaults, except `enforce_paywall` defaults to **true**, so Free limits still apply.

For local-only with HTTP unchanged, either add on the server:

```yaml
billing.enforce_paywall: false
```

or use `merge_local: true` + local `values.yml` as above.

---

## Grant Pro without Stripe

To test second budget plan, monthly email gate, watchlist cap, etc.:

```bash
PYTHONPATH=backend .venv/bin/python scripts/grant_pro_local.py --email you@example.com
# back to free:
PYTHONPATH=backend .venv/bin/python scripts/grant_pro_local.py --email you@example.com --free
```

Uses SQLite in `data/portfolio.db` (default path).

---

## When you are ready for Stripe (later)

1. Create a free [Stripe](https://stripe.com) account → **Test mode**.
2. Follow [staging-walkthrough.md](staging-walkthrough.md) or use `values.yml` with `billing.enabled: true` + test keys.
3. Optional: switch back to HTTP config and upload keys to the config server.

Until then, **Phase 2 exit** (card → Pro → portal cancel) is intentionally skipped — everything else in the app works locally.