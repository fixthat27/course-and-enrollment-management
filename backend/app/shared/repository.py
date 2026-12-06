"""SQL operations for parameterized reads and allowlisted writes."""

from contextlib import closing

from app.shared.database.connection import get_connection
from app.shared.database.rows import fetch_all_dicts, fetch_one_dict
from app.shared.database.transaction import transaction
from app.shared.validations import supplied_columns


def fetch_all(sql: str, *params) -> list[dict]:
    """Execute a read query on a short-lived SQL Server connection.

    Args:
        sql: Parameterized SQL read statement.
        params: Positional values for ODBC placeholders.

    Returns:
        A list of column-keyed rows in the query's result order.
    """
    with closing(get_connection()) as connection:
        return fetch_all_dicts(connection.cursor().execute(sql, params))


def fetch_one(sql: str, *params) -> dict | None:
    """Execute a single-row read on a short-lived SQL Server connection.

    Args:
        sql: Parameterized SQL read statement.
        params: Positional values for ODBC placeholders.

    Returns:
        The first row as a dictionary, or None.
    """
    with closing(get_connection()) as connection:
        return fetch_one_dict(connection.cursor().execute(sql, params))


def update_row(cursor, table, fields, record_id, changes):
    """Patch supplied allowlisted columns by primary key with OUTPUT INSERTED.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        table: Application-selected table identifier.
        fields: Application-owned allowlist of writable column names.
        record_id: Primary key of the target row.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        The row projected by OUTPUT, or None when the ID is missing.
    """
    columns = supplied_columns(fields, changes)
    assignments = ", ".join(f"{field} = ?" for field in columns)
    projection = ", ".join(f"INSERTED.{field}" for field in ("id", *fields))
    return fetch_one_dict(cursor.execute(
        f"UPDATE dbo.{table} SET {assignments} OUTPUT {projection} WHERE id = ?",
        [changes[field] for field in columns] + [record_id],
    ))


def delete_row(table: str, record_id: int) -> bool:
    """Delete a row by primary key with OUTPUT DELETED.

    Args:
        table: Application-selected table identifier.
        record_id: Primary key of the target row.

    Returns:
        True when SQL Server returned a deleted ID.
    """
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute(f"DELETE FROM dbo.{table} OUTPUT DELETED.id WHERE id = ?", record_id)
        return cursor.fetchone() is not None
