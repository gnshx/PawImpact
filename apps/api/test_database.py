import pytest

from apps.api.database import connect, migrate


def test_fail_closed(monkeypatch):
    monkeypatch.setenv("PAW_DATABASE", "neon")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="Missing Neon"):
        connect()
    monkeypatch.setenv("PAW_DATABASE", "typo")
    with pytest.raises(ValueError):
        connect()


def test_schema_migrations_are_atomic(monkeypatch):
    monkeypatch.setenv("PAW_DATABASE", "local")
    with connect() as conn:
        assert (
            conn.execute("select current_schema() as name").fetchone()["name"]
            == "public"
        )
        assert migrate(conn)
        assert not migrate(conn)
        assert (
            conn.execute("select current_schema() as name").fetchone()["name"]
            == "pawimpact"
        )
        conn.execute("update schema_history set digest='changed' where name='001.sql'")
        with pytest.raises(ValueError, match="Changed migration"):
            migrate(conn)
        conn.rollback()
        assert (
            conn.execute("select current_schema() as name").fetchone()["name"]
            == "public"
        )


def test_neon_requires_verified_tls(monkeypatch):
    from apps.api import database

    monkeypatch.setenv("DATABASE_URL", "pool-placeholder")
    monkeypatch.setenv("DATABASE_URL_UNPOOLED", "direct-placeholder")
    monkeypatch.setattr(
        database.psycopg, "connect", lambda url, **kwargs: (url, kwargs)
    )
    for direct, expected in [(False, "pool-placeholder"), (True, "direct-placeholder")]:
        target, opts = database.neon_connection(direct=direct)
        assert target == expected
        assert opts["sslmode"] == "verify-full"
        assert opts["sslrootcert"]
        assert opts["prepare_threshold"] is None
