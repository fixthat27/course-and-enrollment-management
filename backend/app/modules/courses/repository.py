"""SQL Server queries for courses."""

def lecturers_by_name(cursor, name):
    """Find up to two lecturer accounts by case-insensitive exact name under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        name: Lecturer's full name.

    Returns:
        Rows with id and status, ordered by id so the caller can detect ambiguity.
    """
    return cursor.execute("""
        SELECT TOP (2) id, status FROM dbo.Users WITH (HOLDLOCK)
        WHERE UPPER(role) = 'LECTURER' AND UPPER(full_name) = UPPER(?) ORDER BY id
    """, name).fetchall()
