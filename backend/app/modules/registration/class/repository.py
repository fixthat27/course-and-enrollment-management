"""SQL Server queries for registration class."""

from app.modules.registration.repository import CLASS_OUTPUT
from app.shared.database.rows import fetch_one_dict
from app.shared.repository import fetch_all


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


def offering_class_page(offering_id, manager, limit, offset):
    """Keep the total on empty pages and aggregate enrollments only for the requested classes."""
    rows = fetch_all("""
        WITH visible AS (
            SELECT cl.id, cl.offering_id, cl.class_code, cl.lecturer_id, cl.room,
                   cl.day_of_week, cl.start_time, cl.end_time, cl.capacity, cl.status
            FROM dbo.CourseClasses cl
            JOIN dbo.CourseOfferings o ON o.id = cl.offering_id
            JOIN dbo.Courses c ON c.id = o.course_id
            WHERE o.id = ? AND (? = 1 OR
                (c.status = 'Active' AND o.status = 'Open' AND cl.status = 'Open'))
        ), page_rows AS (
            SELECT * FROM visible ORDER BY day_of_week, start_time, id
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        )
        SELECT totals.total, p.*, u.full_name AS lecturer_name, seats.enrolled_count,
               p.capacity - seats.enrolled_count AS remaining_seats
        FROM (SELECT COUNT(*) AS total FROM visible) totals
        LEFT JOIN page_rows p ON 1 = 1
        LEFT JOIN dbo.Users u ON u.id = p.lecturer_id
        CROSS APPLY (
            SELECT COUNT(*) AS enrolled_count
            FROM dbo.StudentClassRequests xr
            JOIN dbo.StudentEnrollments e ON e.class_request_id = xr.id
            WHERE xr.class_id = p.id AND e.status IN ('Verified', 'Studying', 'Completed')
        ) seats
        ORDER BY p.day_of_week, p.start_time, p.id
    """, offering_id, int(manager), offset, limit)
    return {"items": rows if rows[0]["id"] is not None else [],
            "total": rows[0]["total"], "limit": limit, "offset": offset}
