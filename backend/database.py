"""SQLite by default; PostgreSQL when DATABASE_URL / database.url is set."""

from __future__ import annotations

import re
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from settings import database_url

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "portfolio.db"

_DB_LOCK = threading.RLock()
_SQLITE_CONN: sqlite3.Connection | None = None
_PG_POOL: Any = None

_PLACEHOLDER_RE = re.compile(r"\?")


class IntegrityError(Exception):
    """Raised on unique constraint violations (both backends)."""


class DbCursor:
    def __init__(self, raw: Any, *, lastrowid: int | None = None):
        self._raw = raw
        self.lastrowid = lastrowid if lastrowid is not None else getattr(raw, "lastrowid", None)
        self.rowcount = raw.rowcount if raw is not None else -1

    def fetchone(self) -> Any:
        if self._raw is None:
            return None
        return self._raw.fetchone()

    def fetchall(self) -> list:
        if self._raw is None:
            return []
        return self._raw.fetchall()

    def __iter__(self):
        if self._raw is None:
            return iter(())
        return iter(self._raw)


class DbConnection:
    """Subset of sqlite3.Connection used by db.py."""

    def __init__(self, raw: Any, *, postgres: bool):
        self._raw = raw
        self._postgres = postgres

    def _adapt_sql(self, sql: str) -> str:
        if not self._postgres:
            return sql
        sql = _PLACEHOLDER_RE.sub("%s", sql)
        sql = re.sub(r"\bexcluded\.", "EXCLUDED.", sql, flags=re.IGNORECASE)
        return sql

    def _insert_returning(self, sql: str) -> tuple[str, bool]:
        trimmed = sql.strip()
        upper = trimmed.upper()
        if not upper.startswith("INSERT"):
            return sql, False
        if "RETURNING" in upper:
            return sql, False
        if "INTO" not in upper:
            return sql, False
        if "ON CONFLICT" in upper:
            return sql, False
        return trimmed.rstrip(";") + " RETURNING id", True

    def execute(self, sql: str, params: tuple | list = ()) -> DbCursor:
        sql = self._adapt_sql(sql)
        if self._postgres:
            import psycopg

            insert_sql, add_returning = self._insert_returning(sql)
            try:
                cur = self._raw.execute(insert_sql, params)
            except psycopg.IntegrityError as exc:
                raise IntegrityError(str(exc)) from exc
            lastrowid = None
            if add_returning:
                row = cur.fetchone()
                if row is not None:
                    lastrowid = int(row[0])
            return DbCursor(cur, lastrowid=lastrowid)
        try:
            cur = self._raw.execute(sql, params)
        except sqlite3.IntegrityError as exc:
            raise IntegrityError(str(exc)) from exc
        return DbCursor(cur)

    def executemany(self, sql: str, params_seq: list) -> None:
        sql = self._adapt_sql(sql)
        if self._postgres:
            import psycopg

            try:
                with self._raw.cursor() as cur:
                    cur.executemany(sql, params_seq)
            except psycopg.IntegrityError as exc:
                raise IntegrityError(str(exc)) from exc
            return
        try:
            self._raw.executemany(sql, params_seq)
        except sqlite3.IntegrityError as exc:
            raise IntegrityError(str(exc)) from exc


def uses_postgres() -> bool:
    return bool((database_url() or "").strip())


def database_backend() -> str:
    return "postgres" if uses_postgres() else "sqlite"


def _open_sqlite() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _get_pg_pool():
    global _PG_POOL
    if _PG_POOL is not None:
        return _PG_POOL
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    url = database_url().strip()
    _PG_POOL = ConnectionPool(
        url,
        min_size=1,
        max_size=5,
        kwargs={"row_factory": dict_row, "autocommit": False},
    )
    return _PG_POOL


def table_columns(conn: DbConnection, table: str) -> set[str]:
    if conn._postgres:
        raw = conn._raw.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            """,
            (table,),
        )
        return {row["column_name"] for row in raw.fetchall()}
    rows = conn._raw.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"] for row in rows}


@contextmanager
def _connect() -> Iterator[DbConnection]:
    if uses_postgres():
        pool = _get_pg_pool()
        with pool.connection() as raw:
            conn = DbConnection(raw, postgres=True)
            try:
                yield conn
                raw.commit()
            except Exception:
                raw.rollback()
                raise
        return

    global _SQLITE_CONN
    with _DB_LOCK:
        try:
            if _SQLITE_CONN is None:
                _SQLITE_CONN = _open_sqlite()
            yield DbConnection(_SQLITE_CONN, postgres=False)
            _SQLITE_CONN.commit()
        except Exception:
            if _SQLITE_CONN is not None:
                try:
                    _SQLITE_CONN.rollback()
                except Exception:
                    pass
            raise


def close_db() -> None:
    global _SQLITE_CONN, _PG_POOL
    with _DB_LOCK:
        if _SQLITE_CONN is not None:
            _SQLITE_CONN.close()
            _SQLITE_CONN = None
    if _PG_POOL is not None:
        _PG_POOL.close()
        _PG_POOL = None