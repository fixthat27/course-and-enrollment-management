"""SQL operations shared by the course feature repositories."""

from contextlib import closing

from app.database.connection import get_connection
from app.database.rows import fetch_all_dicts, fetch_one_dict
from app.database.transaction import transaction


def fetch_all(sql: str, *params) -> list[dict]:
    """Execute a read-only query with positional ODBC parameters."""
    with closing(get_connection()) as connection:
        return fetch_all_dicts(connection.cursor().execute(sql, params))


def fetch_one(sql: str, *params) -> dict | None:
    """Read a single record on a short-lived connection."""
    with closing(get_connection()) as connection:
        return fetch_one_dict(connection.cursor().execute(sql, params))


def update_row(cursor, table, fields, record_id, changes):
    """Update allowlisted columns and return the row written by this statement."""
    columns = [field for field in fields if field in changes]
    if not columns:
        raise ValueError("No fields provided for update")
    assignments = ", ".join(f"{field} = ?" for field in columns)
    projection = ", ".join(f"INSERTED.{field}" for field in ("id", *fields))
    return fetch_one_dict(cursor.execute(
        f"UPDATE dbo.{table} SET {assignments} OUTPUT {projection} WHERE id = ?",
        [changes[field] for field in columns] + [record_id],
    ))


def delete_row(table: str, record_id: int) -> bool:
    """Delete one row from a module-selected table; foreign keys protect dependents."""
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute(f"DELETE FROM dbo.{table} OUTPUT DELETED.id WHERE id = ?", record_id)
        return cursor.fetchone() is not None


def lecturer_by_name(cursor, name: str):
    """Resolve a lecturer by name, rejecting names shared by several accounts."""
    rows = cursor.execute("""
        SELECT TOP (2) id, status FROM dbo.Users WITH (HOLDLOCK)
        WHERE UPPER(role) = 'LECTURER' AND UPPER(full_name) = UPPER(?) ORDER BY id
    """, name).fetchall()
    if len(rows) > 1:
        raise ValueError("Lecturer name matches multiple accounts")
    return rows[0] if rows else None


def active_lecturer_id(cursor, name: str) -> int:
    """Require an identifiable, active lecturer for a write command."""
    lecturer = lecturer_by_name(cursor, name)
    if lecturer is None:
        raise ValueError("Lecturer not found")
    if lecturer.status.casefold() != "active":
        raise ValueError("Lecturer is inactive")
    return lecturer.id
