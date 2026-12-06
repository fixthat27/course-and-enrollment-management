"""Database transaction helpers."""

from contextlib import closing, contextmanager
from functools import wraps

import pyodbc

from app.shared.database.connection import get_connection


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


def retry_deadlocks(operation):
    @wraps(operation)
    def run(*args, **kwargs):
        for attempt in range(3):
            try:
                return operation(*args, **kwargs)
            except pyodbc.Error as exc:
                if attempt == 2 or not exc.args or exc.args[0] != "40001":
                    raise

    return run


@contextmanager
def transaction_cursor():
    """Keep all queries on one cursor and close it before commit or rollback."""
    with transaction() as connection, closing(connection.cursor()) as cursor:
        yield cursor
