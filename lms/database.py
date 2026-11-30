"""MySQL connection handling.

Every database operation runs inside `session()`, which opens a connection, commits on
success and rolls back on any error, so loan records and stock counts stay consistent.
"""
from contextlib import contextmanager

import mysql.connector
from mysql.connector import errors

from lms import config


class DatabaseError(Exception):
    """Unexpected database or connection failure. The message is safe to show to the user."""


class BusinessError(Exception):
    """An expected rule violation (e.g. book unavailable). The message is shown to the user."""


def connect():
    try:
        return mysql.connector.connect(
            host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
            password=config.DB_PASSWORD, database=config.DB_NAME,
            connection_timeout=5, charset="utf8mb4",
        )
    except errors.Error as exc:
        raise DatabaseError(
            f"Cannot connect to MySQL database '{config.DB_NAME}' at "
            f"{config.DB_HOST}:{config.DB_PORT} as '{config.DB_USER}'.\n"
            "Check that the MySQL server is running and that the settings in your .env file "
            f"are correct.\n\nDetails: {exc}"
        ) from exc


@contextmanager
def session():
    """Yield a dict cursor inside one transaction."""
    conn = connect()
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        yield cur
        conn.commit()
    except errors.IntegrityError as exc:
        _rollback(conn)
        if exc.errno == 1062:  # duplicate key
            raise BusinessError(
                "That value already exists (for example, the email is already registered)."
            ) from exc
        raise DatabaseError(f"Data integrity error: {exc}") from exc
    except errors.Error as exc:
        _rollback(conn)
        hint = "\nHave you run 'python setup_db.py'?" if exc.errno == 1146 else ""
        raise DatabaseError(f"Database error: {exc}{hint}") from exc
    except Exception:
        _rollback(conn)
        raise
    finally:
        conn.close()


def _rollback(conn):
    try:
        conn.rollback()
    except errors.Error:
        pass


def fetch_all(sql, params=()):
    with session() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql, params=()):
    with session() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def check_connection():
    with session() as cur:
        cur.execute("SELECT 1")
