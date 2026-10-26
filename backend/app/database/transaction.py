"""Database transaction helpers."""

from contextlib import contextmanager

from app.database.connection import get_connection


@contextmanager
def transaction():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
