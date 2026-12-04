# Hosting & data store (Pro SaaS)

## Recommendation

| Environment | Database | Rationale |
|-------------|----------|-----------|
| **Local / self-host** | SQLite (`data/portfolio.db`) | Simple, default when `DATABASE_URL` is unset |
| **Staging / production SaaS** | **PostgreSQL** via `DATABASE_URL` | Concurrent users, provider backups |
| **SQLite long term on multi-tenant paid hosting** | Avoid | Single-file locking and backup limits |

## Target architecture (v1 SaaS)

```text
Browser → HTTPS → App (uvicorn/gunicorn, 2+ workers)
                  → PostgreSQL (when DATABASE_URL is set)
                  → SQLite file (when DATABASE_URL is empty)
                  → Stripe webhooks
                  → SMTP (monthly reports)
                  → External config (properties HTTP) + secrets in env
```

- **Backups:** SQLite → optional file backups; Postgres → provider snapshots (daily, test restore quarterly).
- **Secrets:** `DATABASE_URL`, `STRIPE_*`, `APP_SECRET_KEY`, SMTP in env or properties server — never in git.
- **Static frontend:** Served by FastAPI (current) or CDN in front.

## Current repo status

PostgreSQL is **supported**. The connection layer is `backend/database.py`; schema init runs on startup via `init_db()` in `backend/db.py`.

- Leave `DATABASE_URL` empty → SQLite (local dev, tests).
- Set `DATABASE_URL` → pooled Postgres (`psycopg`).

See [database.md](database.md) for Cloudflare notes and URI examples.

## Operator checklist (Postgres)

| Step | Action |
|------|--------|
| 1 | Create a Postgres database (Cloudflare partner DB, Neon, Supabase, etc.) and a dedicated user. |
| 2 | Set `DATABASE_URL` in env or config server — never commit it. |
| 3 | Deploy the app; `init_db()` creates tables on first start. |
| 4 | Optional: migrate existing SQLite data (manual / pgloader — no bundled importer yet). |
| 5 | Restart workers; verify `/api/health` shows `database_backend: postgres`, then login and budget flows. |
| 6 | Enable automated backups on the provider. |
| 7 | Do not point production at both SQLite and Postgres. |

## Related

- [Database configuration](database.md)
- [Release plan](release-plan.md) Phase 3