"""PostgreSQL DDL for a fresh deploy (final schema, no SQLite-style migrations)."""

from __future__ import annotations

from database import DbConnection


def init_postgres_schema(conn: DbConnection) -> None:
    statements = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        email_encrypted TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        subscription_tier TEXT NOT NULL DEFAULT 'free',
        stripe_customer_id TEXT,
        stripe_subscription_id TEXT,
        subscription_status TEXT,
        current_period_end TEXT,
        trial_ends_at TEXT,
        billing_provider TEXT,
        billing_customer_id TEXT,
        billing_subscription_id TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS purchases (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        company_name TEXT,
        currency TEXT NOT NULL DEFAULT 'USD',
        shares DOUBLE PRECISION NOT NULL CHECK (shares > 0),
        price_per_share DOUBLE PRECISION NOT NULL CHECK (price_per_share > 0),
        purchased_at TEXT NOT NULL,
        notes TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sales (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        company_name TEXT,
        currency TEXT NOT NULL DEFAULT 'USD',
        shares DOUBLE PRECISION NOT NULL CHECK (shares > 0),
        price_per_share DOUBLE PRECISION NOT NULL CHECK (price_per_share > 0),
        sold_at TEXT NOT NULL,
        cost_basis DOUBLE PRECISION NOT NULL,
        proceeds DOUBLE PRECISION NOT NULL,
        realized_gain DOUBLE PRECISION NOT NULL,
        notes TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS suggestion_cache (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        payload TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dividend_ideas_cache (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        payload TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS watchlist_items (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        requested_symbol TEXT,
        company_name TEXT,
        asset_type TEXT NOT NULL DEFAULT 'stock',
        currency TEXT NOT NULL DEFAULT 'USD',
        added_at TEXT NOT NULL,
        price_at_add DOUBLE PRECISION NOT NULL CHECK (price_at_add > 0),
        created_at TEXT NOT NULL,
        price_source TEXT NOT NULL DEFAULT 'yahoo',
        UNIQUE (user_id, symbol)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS notification_settings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        monthly_report_enabled INTEGER NOT NULL DEFAULT 0,
        report_email TEXT NOT NULL DEFAULT '',
        last_sent_month TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS budget_plans (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        start_month TEXT NOT NULL,
        end_month TEXT NOT NULL,
        monthly_amount DOUBLE PRECISION,
        currency TEXT NOT NULL DEFAULT 'EUR',
        include_unplanned INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS budget_plan_items (
        id SERIAL PRIMARY KEY,
        plan_id INTEGER NOT NULL REFERENCES budget_plans(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        requested_symbol TEXT,
        company_name TEXT,
        monthly_amount DOUBLE PRECISION NOT NULL CHECK (monthly_amount > 0),
        position INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sale_lot_allocations (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sale_id INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        currency TEXT NOT NULL,
        purchased_at TEXT NOT NULL,
        shares DOUBLE PRECISION NOT NULL CHECK (shares > 0),
        price_per_share DOUBLE PRECISION NOT NULL,
        sold_at TEXT NOT NULL,
        sale_price_per_share DOUBLE PRECISION NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_purchases_symbol ON purchases(symbol)",
    "CREATE INDEX IF NOT EXISTS idx_purchases_date ON purchases(purchased_at)",
    "CREATE INDEX IF NOT EXISTS idx_purchases_currency ON purchases(currency)",
    "CREATE INDEX IF NOT EXISTS idx_purchases_user ON purchases(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_sales_symbol ON sales(symbol)",
    "CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sold_at)",
    "CREATE INDEX IF NOT EXISTS idx_sales_user ON sales(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_watchlist_user_added ON watchlist_items(user_id, added_at)",
    "CREATE INDEX IF NOT EXISTS idx_budget_plans_user ON budget_plans(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_budget_plan_items_plan ON budget_plan_items(plan_id)",
    "CREATE INDEX IF NOT EXISTS idx_sale_lot_allocations_user ON sale_lot_allocations(user_id)",
    ]
    for sql in statements:
        conn.execute(sql.strip())