"""Run locally with the owner's Neon environment. Never package in the function."""

import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from psycopg import sql

from apps.api.database import migrate, neon_connection


def provision():
    target = Path("artifacts/host-access")
    target.mkdir(mode=0o700, exist_ok=True)
    source = urlsplit(os.environ["DATABASE_URL"])
    with neon_connection(direct=True) as conn:
        if (
            conn.execute("select current_setting('neon.project_id') as id").fetchone()[
                "id"
            ]
            != "shiny-sound-66862766"
        ):
            raise ValueError("Unexpected project")
        created = not conn.execute(
            "select 1 from pg_roles where rolname='pawimpact_runtime'"
        ).fetchone()
        if created:
            password = secrets.token_urlsafe(40)
            conn.execute(
                sql.SQL(
                    "create role pawimpact_runtime login nosuperuser nocreatedb nocreaterole noinherit password {}"
                ).format(sql.Literal(password))
            )
            url = urlunsplit(
                source._replace(
                    netloc="pawimpact_runtime:"
                    + password
                    + "@"
                    + source.netloc.split("@")[-1]
                )
            )
            for name, value in [
                ("DATABASE_URL", url),
                ("CRON_SECRET", secrets.token_urlsafe(36)),
            ]:
                with (target / name).open("x") as out:
                    out.write(value)
        print("Hosted migrations", len(migrate(conn, web=True)))
        conn.execute(Path("deploy/schema.sql").read_text())


if __name__ == "__main__":
    os.umask(0o077)
    provision()
