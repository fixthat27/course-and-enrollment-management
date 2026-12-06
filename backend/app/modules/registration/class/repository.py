"""SQL Server queries for registration class."""

from app.modules.registration.repository import CLASS_OUTPUT
from app.shared.database.rows import fetch_one_dict


def insert_class_request(cursor, course_request_id, student_id, class_id):
    """Insert a Selected class request for a course request and its student.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_request_id: Course request primary key.
        student_id: Student primary key.
        class_id: Class primary key.

    Returns:
        Inserted class request identifiers, status and timestamps.
    """
    cursor.execute("""
        INSERT INTO dbo.StudentClassRequests
            (course_request_id, student_id, class_id, status, selected_at)
    """ + CLASS_OUTPUT + """
        VALUES (?, ?, ?, 'Selected', SYSUTCDATETIME())
    """, course_request_id, student_id, class_id)
    return fetch_one_dict(cursor)


def replace_class_request(cursor, request_id, class_id):
    """Replace the class and refresh selection time only while the request is Selected.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        request_id: Primary key of the request being read or changed.
        class_id: Class primary key.

    Returns:
        The updated class request, or None.
    """
    cursor.execute("""
        UPDATE dbo.StudentClassRequests SET class_id = ?, selected_at = SYSUTCDATETIME()
    """ + CLASS_OUTPUT + """
        WHERE id = ? AND status = 'Selected'
    """, class_id, request_id)
    return fetch_one_dict(cursor)


def delete_class_request(cursor, request_id):
    """Delete the identified class request only while Selected.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        request_id: Primary key of the request being read or changed.

    Returns:
        True when one row was deleted.
    """
    cursor.execute("""
        DELETE FROM dbo.StudentClassRequests
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return cursor.rowcount == 1
