from contextlib import contextmanager
from pathlib import Path
import sqlite3
from uuid import uuid4

SCHEMA = Path(__file__).resolve().parents[1] / "migrations"


def new_id():
    return uuid4().hex


class Store:
    def __init__(self, conn, postgres):
        self.conn = conn
        self.postgres = postgres

    def execute(self, sql, *args):
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.conn.execute(sql, args)

    def one(self, sql, *args):
        row = self.execute(sql, *args).fetchone()
        return dict(row) if row is not None else None

    def many(self, sql, *args):
        return [dict(row) for row in self.execute(sql, *args).fetchall()]


@contextmanager
def transaction(url):
    postgres = url.startswith(("postgresql://", "postgres://"))
    if postgres:
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(url, row_factory=dict_row)
    else:
        conn = sqlite3.connect(url)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield Store(conn, postgres)
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def migrate(url):
    with transaction(url) as db:
        for script in sorted(SCHEMA.glob("*.sql")):
            for statement in script.read_text().split(";"):
                if statement.strip():
                    db.execute(statement)
