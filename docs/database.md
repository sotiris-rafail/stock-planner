# Database: SQLite vs PostgreSQL

The app picks the backend at startup:

| Condition | Backend | Storage |
|-----------|---------|---------|
| `DATABASE_URL` empty / unset | **SQLite** | `data/portfolio.db` |
| `DATABASE_URL` set to a Postgres URL | **PostgreSQL** | Managed instance |

Configure via `values.yml` / config server (`DATABASE_URL`) or `application.yml`:

```yaml
database:
  url: ${DATABASE_URL}
```

You can also set the `DATABASE_URL` environment variable directly (it wins when the YAML value is empty).

## Local development

Leave `DATABASE_URL` blank. Tests and README flows keep using an isolated SQLite file.

## Cloudflare and PostgreSQL

Cloudflare’s free tier includes about **500 MB** of database storage. Typical setups:

- **D1** is SQLite-shaped, not Postgres — use the default SQLite file only if you run on a single machine with local disk.
- **Hyperdrive** in front of an external Postgres (Neon, Supabase, etc.) is a common pattern when the app runs in Containers or on a VPS.
- Whatever you choose, set `DATABASE_URL` to a standard Postgres URI, for example:

```text
postgresql://user:password@host.example/dbname?sslmode=require
```

On first start the app runs `init_db()` and creates tables (Postgres DDL in `backend/db_schema_postgres.py`).

## Backups

- **SQLite:** Optional scheduled copies of `portfolio.db` (see `backup.*` settings).
- **PostgreSQL:** File backups are skipped automatically; use your provider’s snapshots (enable them in the Cloudflare or Neon dashboard).

## Health check

`GET /api/health` includes `database_backend`: `sqlite` or `postgres`.

## Migrating existing SQLite data

There is no bundled import tool yet. For a one-off move, export CSV from the app (where enabled) or use `pgloader` / custom scripts against `data/portfolio.db` before pointing production at Postgres.