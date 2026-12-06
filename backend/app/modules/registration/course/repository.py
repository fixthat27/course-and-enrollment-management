"""SQL Server queries for registration course."""

from app.shared.database.rows import fetch_one_dict


def course_request_exists(cursor, student_id, offering_id):
    """Find a request for the same student and offering, regardless of status.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        offering_id: Offering primary key.

    Returns:
        True when the pair exists.
    """
    cursor.execute("""
        SELECT id FROM dbo.StudentCourseRequests
        WHERE student_id = ? AND offering_id = ?
    """, student_id, offering_id)
    return cursor.fetchone() is not None


def insert_course_request(cursor, student_id, offering_id):
    """Insert a Selected course request with the database's UTC timestamp.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        offering_id: Offering primary key.

    Returns:
        Inserted request columns, including the nullable lock time.
    """
    cursor.execute("""
        INSERT INTO dbo.StudentCourseRequests (student_id, offering_id, status, selected_at)
        OUTPUT INSERTED.id, INSERTED.student_id, INSERTED.offering_id, INSERTED.status,
               INSERTED.selected_at, INSERTED.locked_at
        VALUES (?, ?, 'Selected', SYSUTCDATETIME())
    """, student_id, offering_id)
    return fetch_one_dict(cursor)


def course_request_has_dependents(cursor, request_id):
    """Check class requests and enrollments referencing the course request.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        request_id: Primary key of the request being read or changed.

    Returns:
        True when either relationship exists.
    """
    cursor.execute("""
        SELECT CASE WHEN EXISTS (
            SELECT 1 FROM dbo.StudentClassRequests WHERE course_request_id = ?
        ) OR EXISTS (
            SELECT 1 FROM dbo.StudentEnrollments WHERE course_request_id = ?
        ) THEN 1 ELSE 0 END
    """, request_id, request_id)
    return bool(cursor.fetchone()[0])


def delete_course_request(cursor, request_id):
    """Delete the identified course request only while Selected.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        request_id: Primary key of the request being read or changed.

    Returns:
        True when one row was deleted.
    """
    cursor.execute("""
        DELETE FROM dbo.StudentCourseRequests
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return cursor.rowcount == 1
