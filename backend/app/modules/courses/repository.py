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
        SELECT TOP (2) u.id, u.status FROM dbo.Users u WITH (HOLDLOCK)
        JOIN dbo.Lecturers l WITH (HOLDLOCK) ON l.id = u.id
        WHERE UPPER(role) = 'LECTURER' AND UPPER(full_name) = UPPER(?) ORDER BY u.id
    """, name).fetchall()


def lecturer_by_id(cursor, lecturer_id):
    """Read a lecturer profile and account under a shared transaction lock.

    Args:
        cursor: Command cursor.
        lecturer_id: Lecturer primary key.

    Returns:
        Account status or None when the role or profile is missing.
    """
    return cursor.execute("""
        SELECT u.status FROM dbo.Lecturers l WITH (HOLDLOCK)
        JOIN dbo.Users u WITH (HOLDLOCK) ON u.id = l.id
        WHERE l.id = ? AND UPPER(u.role) = 'LECTURER'
    """, lecturer_id).fetchone()
