"""Database access; every connection is closed after the request."""
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import db_settings


@contextmanager
def connection():
    # psycopg's connection context commits on success, rolls back on error.
    with psycopg.connect(**db_settings(), row_factory=dict_row) as conn:
        yield conn


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    with connection() as conn, conn.cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def check_database() -> None:
    fetch_all("SELECT 1")
