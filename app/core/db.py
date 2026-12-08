"""PostgreSQL access: a small thread-safe connection pool shared by all Streamlit sessions."""
import contextlib
import os
import threading

import psycopg2
import psycopg2.extras
import psycopg2.pool

_pool = None
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    roll_no      TEXT NOT NULL,
    reg_no       TEXT NOT NULL,
    name         TEXT NOT NULL,
    program      TEXT,
    semester     TEXT,
    subject_code TEXT NOT NULL,
    subject_name TEXT NOT NULL,
    credits      INT  NOT NULL,
    marks        INT  NOT NULL,
    PRIMARY KEY (roll_no, subject_code)
);
CREATE INDEX IF NOT EXISTS idx_results_lookup ON results (roll_no, reg_no);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS orders (
    id          SERIAL PRIMARY KEY,
    student     TEXT NOT NULL,
    roll_no     TEXT,
    items       JSONB NOT NULL,
    total       INT NOT NULL,
    pickup_slot TEXT,
    status      TEXT NOT NULL DEFAULT 'Placed',
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);
"""


def _get_pool():
    global _pool
    if _pool is None:
        with _lock:
            if _pool is None:
                _pool = psycopg2.pool.ThreadedConnectionPool(
                    1, 10,
                    dsn=os.getenv("DATABASE_URL", "postgresql://campus:campus@localhost:5432/campus"),
                    connect_timeout=3,
                )
    return _pool


@contextlib.contextmanager
def cursor():
    """Yield a dict cursor inside a transaction (commit on success, rollback on error)."""
    pool = _get_pool()
    conn = pool.getconn()
    broken = False
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                yield cur
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        broken = True  # e.g. the DB restarted: throw this connection away
        raise
    finally:
        pool.putconn(conn, close=broken)


def init():
    with cursor() as cur:
        cur.execute(SCHEMA)


def ping():
    with cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        return cur.fetchone()["ok"] == 1
