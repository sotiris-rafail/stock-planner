from __future__ import annotations


def test_database_backend_defaults_to_sqlite(monkeypatch):
    import database
    from settings import reload_configuration

    monkeypatch.delenv("DATABASE_URL", raising=False)
    reload_configuration()
    database.close_db()
    assert database.uses_postgres() is False
    assert database.database_backend() == "sqlite"