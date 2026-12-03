import os
import threading
import time
import psycopg
from psycopg.rows import dict_row


class ThreadLocalDB:
    """Thread-local PostgreSQL connection proxy so concurrent requests do not share transactions."""

    def __init__(self, dsn: str):
        self._dsn = dsn
        self._local = threading.local()

    def _connect_with_retry(self) -> psycopg.Connection:
        last_err = None
        for attempt in range(10):
            try:
                return psycopg.connect(self._dsn, row_factory=dict_row)
            except psycopg.OperationalError as exc:
                last_err = exc
                time.sleep(min(0.5 * (attempt + 1), 3.0))
        raise last_err

    def _conn(self) -> psycopg.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None or conn.closed:
            conn = self._connect_with_retry()
            self._local.conn = conn
        return conn

    def execute(self, query: str, params=()):
        return self._conn().execute(query, params)

    def executemany(self, query: str, params_seq):
        with self._conn().cursor() as cur:
            cur.executemany(query, params_seq)

    def commit(self):
        self._conn().commit()

    def rollback(self):
        self._conn().rollback()

    def close(self):
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None


def connect(default_db: str):
    dsn = os.getenv(
        "DATABASE_URL",
        f"postgresql://shopsphere:shopsphere_password@localhost:5432/{default_db}",
    )
    return ThreadLocalDB(dsn)


def rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


def row(cursor):
    result = cursor.fetchone()
    return dict(result) if result else None
