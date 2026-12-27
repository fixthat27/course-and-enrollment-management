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
    """Patch supplied allowlisted columns by primary key and read back the row after triggers.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        table: Application-selected table identifier.
        fields: Application-owned allowlist of writable column names.
        record_id: Primary key of the target row.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        The persisted row, or None when the ID is missing.
    """
    columns = supplied_columns(fields, changes)
    assignments = ", ".join(f"{field} = ?" for field in columns)
    projection = ", ".join(("id", *fields))
    cursor.execute(
        f"""DECLARE @changed TABLE (id INT);
            UPDATE dbo.{table} SET {assignments} OUTPUT INSERTED.id INTO @changed WHERE id = ?;
            SELECT {projection} FROM dbo.{table} WHERE id IN (SELECT id FROM @changed);""",
        [changes[field] for field in columns] + [record_id],
    )
    while cursor.description is None and cursor.nextset():
        pass
    return fetch_one_dict(cursor)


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


# A future term is not historical just because is_current is false.
PAST_TERM = """EXISTS (
    SELECT 1 FROM dbo.Terms current_term WHERE current_term.is_current = 1
      AND (current_term.academic_year > t.academic_year OR
           (current_term.academic_year = t.academic_year AND current_term.semester > t.semester))
)"""


_ORDERS = {
    "id": "id", "academic_year": "academic_year DESC, semester DESC, id",
    "semester": "semester DESC, academic_year DESC, id",
    "full_name": "full_name, id",
    "catalog_department": "department_name, course_code, id",
    "catalog_name": "title, id", "catalog_code": "course_code, id",
    "offerings_department": "department_name, course_code, id",
    "offerings_name": "course_name, id", "offerings_code": "course_code, id",
    "class_department": "department_name, class_code, id",
    "class_name": "title, class_code, id", "class_code": "class_code, id",
    "lecturer_department": "CASE WHEN department_name IS NULL THEN 1 ELSE 0 END, department_name, full_name, id",
    "lecturer_name": "full_name, id", "lecturer_code": "lecturer_code, id",
    "history_department": "academic_year DESC, semester DESC, department_name, course_code, id",
    "history_name": "academic_year DESC, semester DESC, title, id",
    "history_code": "academic_year DESC, semester DESC, course_code, id",
    "schedule": "day_of_week, start_time, class_id", "score": "row_number", "demand": "demand_rank, id",
}


def list_order(resource, sort):
    """Resolve a validated list sort key to static SQL for both paged and array responses."""
    return _ORDERS[f"{resource}_{sort}"]


def fetch_page(select_sql, limit, offset, *params, sort="id"):
    """Page a code-owned SELECT with a unique id and retain totals on empty pages.

    Args:
        select_sql: Static SQL projection with optional parameterized predicates.
        limit: Maximum rows.
        offset: Rows to skip.
        sort: Allowlisted ordering with a unique tie breaker.
        params: Values bound to the SELECT predicates.

    Returns:
        Page envelope including the total before pagination.
    """
    order = _ORDERS[sort]
    rows = fetch_all(f"""
        WITH matches AS ({select_sql}),
        page_rows AS (
            SELECT * FROM matches ORDER BY {order} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        )
        SELECT totals.total, p.* FROM (SELECT COUNT(*) AS total FROM matches) totals
        LEFT JOIN page_rows p ON 1 = 1 ORDER BY {order}
    """, *params, offset, limit)
    total = rows[0]["total"]
    items = rows if rows[0]["id"] is not None else []
    for row in items:
        del row["total"]
    return {"items": items, "total": total, "limit": limit, "offset": offset}
