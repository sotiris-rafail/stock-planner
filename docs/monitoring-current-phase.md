# Monitoring — current phase (dogfood & beta, no payments)

Use this while following [moving-forward.md](moving-forward.md) **Phases A–C**. No Sentry, Postgres ops, or Stripe webhook monitoring yet — see [release-plan.md](release-plan.md) Phase 3 when you reach Phase D.

**North-star:** if Budget/Progress math is wrong or the app won’t start, you need to know within a day (solo) or within hours (shared beta host).

---

## What to skip for now

| Deferred | Why |
|----------|-----|
| Sentry / error SaaS | Overkill for 1–5 users on a single host |
| Uptime SaaS (unless beta is on a public URL) | Local `127.0.0.1` is you-at-keyboard |
| Stripe webhook dashboards | Billing not in scope |
| Platform rate limits / WAF | Low traffic; quote `RateLimited` is enough |
| Postgres provider metrics | SQLite unless you already host multi-user on Postgres |

---

## Daily (30 seconds) — while the API is running

| # | Check | How | Act if bad |
|---|--------|-----|------------|
| D1 | App responds | Browser or `curl -s http://127.0.0.1:8000/api/health` | Restart uvicorn; read last lines of `data/logs/app.log` |
| D2 | Core loop | Open **Budget** after any **Progress** edit | Fix app bug before inviting others |
| D3 | Quotes usable | On `/api/health`, `quotes_ok: true` (or refresh once in UI) | Check internet; Yahoo may be slow — see `quotes_delayed` |

---

## Weekly (5–10 minutes)

| # | Check | How | Act if bad |
|---|--------|-----|------------|
| W1 | Log errors | `grep -i error data/logs/app.log \| tail -20` (or open latest daily file) | Open traceback; file issue / fix before beta |
| W2 | Health snapshot | `curl -s http://127.0.0.1:8000/api/health \| python -m json.tool` | Note fields below |
| W3 | Backup | Health: `backup_ok: true`, `last_backup_at` recent (if `backup.enabled`) | Fix `backup_error` in health JSON; check disk space under `data/backups` |
| W4 | Data safety | **Account → Export** (if enabled) or copy `data/portfolio.db` | Keep one off-machine copy per week during beta |
| W5 | Config sanity | `PYTHONPATH=backend .venv/bin/python scripts/check_billing_config.py` | **NOT READY is OK** in this phase; only worry if you enabled paywall without Stripe |

### `/api/health` fields worth reading

| Field | Good enough in this phase |
|-------|---------------------------|
| `status` | `"ok"` |
| `database_backend` | `"sqlite"` (typical local) |
| `smtp_enabled` | `false` unless you test email |
| `quotes_ok` / `quotes_delayed` | OK or delayed briefly after idle |
| `backup_enabled` / `backup_ok` | `true` / `true` when backups on |
| `backup_error` | absent or `null` |

---

## Before inviting beta users (Phase C) — one-time on shared host

If beta runs on **your machine only**, keep **Daily + Weekly** above.

If beta runs on a **small VPS / tunnel URL** (e.g. staging without Stripe):

| # | Check | Tool | Act if bad |
|---|--------|------|------------|
| B1 | HTTPS reachable | Browser from phone (not on Wi‑Fi) | Fix DNS / TLS / firewall |
| B2 | Health from outside | `curl https://your-host/api/health` | Same as D1 |
| B3 | `APP_SECRET_KEY` stable | Set once in `values.yml`; do not rotate mid-beta | Users would be logged out / broken sessions |
| B4 | Paywall | `billing.enforce_paywall: false` **or** grant Pro via `scripts/grant_pro_local.py` | Avoid “upgrade” with no checkout |
| B5 | Optional uptime | Free ping every 15 min on `/api/health` (UptimeRobot, etc.) | Email you when host is down |

---

## What to watch per user (beta, not tooling)

| Signal | How you know | Priority |
|--------|----------------|----------|
| Can’t register / login | User message | P0 |
| Budget totals wrong vs Help | User + you reproduce | P0 |
| Crash on save (Progress/Budget) | Log traceback + user | P0 |
| Quotes stale > 1 day | Health `quotes_delayed`, user complaint | P1 |
| SMTP / monthly email | Only if you turned SMTP on | P1 |
| Greek / mobile layout | Beta feedback doc | P2 |

Collect notes in `docs/beta-feedback.md` (template in [moving-forward.md](moving-forward.md)).

---

## Red flags → stop and fix before more users

1. Repeated 500s on Budget or Progress APIs (see logs).
2. `data/portfolio.db` missing or zero bytes after restart.
3. Backups enabled but `backup_ok: false` for > 48 hours.
4. You can’t reproduce the monthly loop yourself for two weeks.

---

## Commands (copy-paste)

```bash
# Health (local)
curl -s http://127.0.0.1:8000/api/health | python3 -m json.tool

# Billing readiness (NOT READY is expected without Stripe)
PYTHONPATH=backend .venv/bin/python scripts/check_billing_config.py

# List DB backups
python restore_db.py list

# Tests before sharing a build
PYTHONPATH=backend .venv/bin/pytest -q
```

---

## When this list expires

Move to **Phase 3 monitoring** ([hosting.md](hosting.md), [release-plan.md](release-plan.md)) when **all** are true:

- Phase C beta exit met  
- Staging URL + Stripe test mode  
- Postgres (or committed multi-user SQLite host with clear backup owner)

Then add: Sentry (or equivalent), uptime, Postgres backup alerts, Stripe webhook monitoring, and API abuse rate limits.