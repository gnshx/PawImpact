"""Explicit connection targets keep Docker tests independent of the Neon link."""

import os
import ssl
from hashlib import sha256
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def hosted():
    return os.getenv("PAW_HOSTED") == "1"


def neon_connection(*, direct=False):
    url = os.getenv("DATABASE_URL_UNPOOLED") if direct else None
    url = url or os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Missing Neon database configuration")
    bundle = Path("/etc/ssl/certs/ca-certificates.crt")
    ca = ssl.get_default_verify_paths().cafile or (
        str(bundle) if bundle.is_file() else "system"
    )
    return psycopg.connect(
        url,
        row_factory=dict_row,
        sslmode="verify-full",
        sslrootcert=ca,
        connect_timeout=15,
        prepare_threshold=None,
    )


def connect():
    target = os.getenv("PAW_DATABASE", "local")
    if target == "neon":
        conn = neon_connection()
        try:
            conn.execute(
                "SET LOCAL search_path TO pawimpact_web"
                if hosted()
                else "SET LOCAL search_path TO pawimpact"
            )
        except Exception:
            conn.close()
            raise
        return conn
    if target != "local":
        raise ValueError("Unknown PAW_DATABASE")
    return psycopg.connect(
        host="127.0.0.1",
        port=int(os.getenv("PAW_PORT", "55439")),
        user="paw",
        dbname="paw",
        password=os.environ["POSTGRES_PASSWORD"],
        row_factory=dict_row,
    )


def migrate(conn, *, web=False):
    """Caller owns the transaction. Reject unrelated schemas and changed history."""
    conn.execute("SET LOCAL lock_timeout = '10s'")
    conn.execute("SELECT pg_advisory_xact_lock(743693256)")
    schema = "pawimpact_web" if web else "pawimpact"
    exists = conn.execute(
        "select to_regnamespace(%s) is not null as found", (schema,)
    ).fetchone()["found"]
    if not exists:
        conn.execute(
            psycopg.sql.SQL("CREATE SCHEMA {}").format(psycopg.sql.Identifier(schema))
        )
    conn.execute(
        psycopg.sql.SQL("SET LOCAL search_path TO {}").format(
            psycopg.sql.Identifier(schema)
        )
    )
    if not exists:
        conn.execute(
            "CREATE TABLE schema_history(name text primary key, digest text not null, applied timestamptz not null default now())"
        )
    history = {
        r["name"]: r["digest"]
        for r in conn.execute("select name,digest from schema_history")
    }
    files = sorted(Path(__file__).with_name("migrations").glob("*.sql"))
    if not files or set(history) != {p.name for p in files[: len(history)]}:
        raise ValueError("Unexpected migration history")
    applied = []
    for path in files:
        sql = path.read_bytes()
        digest = sha256(sql).hexdigest()
        if path.name in history:
            if history[path.name] != digest:
                raise ValueError("Changed migration " + path.name)
            continue
        conn.execute(sql.decode("utf-8"))
        conn.execute(
            "insert into schema_history(name,digest) values (%s,%s)",
            (path.name, digest),
        )
        applied.append(path.name)
    conn.execute(
        "select 1 from published_cases,open_issues,supporters,activity_log limit 0"
    )
    return applied


if __name__ == "__main__":
    if os.getenv("PAW_DATABASE") != "neon":
        raise SystemExit("Set PAW_DATABASE=neon explicitly for Neon migrations")
    with neon_connection(direct=True) as connection:
        applied = migrate(connection)
    print("PawImpact migrations applied", len(applied))
