"""SQL Server queries for courses class."""

from ..utils import search_rows
from app.shared.database.rows import fetch_one_dict
from app.shared.repository import PAST_TERM, delete_row, fetch_all, fetch_one, fetch_page, update_row


_CLASS_SELECT = """
    SELECT cl.id, cl.offering_id, cl.class_code, cl.lecturer_id, u.full_name AS lecturer_name,
           cl.room, cl.day_of_week, cl.start_time, cl.end_time, cl.capacity, cl.status,
           c.course_code, c.title, d.name AS department_name, t.academic_year, t.semester, t.is_current,
           t.academic_year * 10 + t.semester AS term, seats.enrolled_count, cl.capacity - seats.enrolled_count AS remaining_seats
    FROM dbo.CourseClasses AS cl
    JOIN dbo.CourseOfferings o ON cl.offering_id = o.id
    JOIN dbo.Courses c ON c.id = o.course_id
    JOIN dbo.Departments d ON d.id = c.department_id
    JOIN dbo.Terms t ON t.id = o.term_id
    LEFT JOIN dbo.Users AS u ON u.id = cl.lecturer_id
    CROSS APPLY (
        SELECT COUNT(*) AS enrolled_count FROM dbo.StudentClassRequests r
        JOIN dbo.StudentEnrollments e ON e.class_request_id = r.id WHERE r.class_id = cl.id
    ) seats
"""


_CLASS_FIELDS = (
    "offering_id", "class_code", "lecturer_id", "room", "day_of_week",
    "start_time", "end_time", "capacity", "status",
)


def get_classes_by_offering_id(offering_id: int) -> list[dict]:
    """List classes of one offering with their assigned lecturer names.

    Args:
        offering_id: Offering primary key.

    Returns:
        Rows ordered by weekday, start time and class ID.
    """
    return fetch_all(_CLASS_SELECT + """
        WHERE cl.offering_id = ? ORDER BY cl.day_of_week, cl.start_time, cl.id
    """, offering_id)


def get_course_class_by_id(class_id: int) -> dict | None:
    """Join a class to its lecturer account by class ID.

    Args:
        class_id: Class primary key.

    Returns:
        The stored class and lecturer name, or None.
    """
    return fetch_one(_CLASS_SELECT + " WHERE cl.id = ?", class_id)


def assignment_exists(cursor, offering_id, lecturer_id):
    """Check for an active lecturer participating in the offering's course under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_id: Offering primary key.
        lecturer_id: Lecturer primary key.

    Returns:
        True when the lecturer can be assigned.
    """
    return cursor.execute("""
        SELECT 1 FROM dbo.CourseOfferings AS o WITH (HOLDLOCK)
        JOIN dbo.LecturersCourseParticipations AS p WITH (HOLDLOCK) ON p.course_id = o.course_id
        JOIN dbo.Users AS u WITH (HOLDLOCK) ON u.id = p.lecturer_id
        WHERE o.id = ? AND p.lecturer_id = ? AND UPPER(u.status) = 'ACTIVE' AND UPPER(u.role) = 'LECTURER'
    """, offering_id, lecturer_id).fetchone() is not None


def teaching_conflict(cursor, lecturer_id, term_id, day, start, end, exclude_id):
    """Serialize concurrent assignments even when this lecturer has no classes yet."""
    cursor.execute("SELECT id FROM dbo.Lecturers WITH (UPDLOCK, HOLDLOCK) WHERE id = ?", lecturer_id).fetchone()
    return cursor.execute("""
        SELECT TOP (1) cl.class_code
        FROM dbo.CourseClasses cl WITH (HOLDLOCK)
        JOIN dbo.CourseOfferings o WITH (HOLDLOCK) ON o.id = cl.offering_id
        WHERE cl.lecturer_id = ? AND o.term_id = ? AND cl.day_of_week = ?
          AND cl.start_time < ? AND cl.end_time > ? AND cl.id <> ?
    """, lecturer_id, term_id, day, end, start, exclude_id).fetchval()


def class_has_requests(cursor, class_id):
    """Check for any student request referencing a class while holding the matching range.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        True when at least one request exists.
    """
    return cursor.execute("""
        SELECT TOP (1) id FROM dbo.StudentClassRequests WITH (HOLDLOCK) WHERE class_id = ?
    """, class_id).fetchone() is not None


def count_enrollments(cursor, class_id):
    """Count all enrollments joined through this class's requests under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        The total across all enrollment statuses.
    """
    return cursor.execute("""
        SELECT COUNT_BIG(*) FROM dbo.StudentClassRequests AS r WITH (HOLDLOCK)
        JOIN dbo.StudentEnrollments AS e WITH (HOLDLOCK) ON e.class_request_id = r.id
        WHERE r.class_id = ?
    """, class_id).fetchval()


def lock_class(cursor, class_id):
    """Read the class under UPDLOCK and HOLDLOCK before editing it.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        The stored assignment, capacity and times, or None.
    """
    return cursor.execute("""
        SELECT offering_id, lecturer_id, capacity, day_of_week, start_time, end_time
        FROM dbo.CourseClasses WITH (UPDLOCK, HOLDLOCK) WHERE id = ?
    """, class_id).fetchone()


def insert_class(cursor, values):
    """Insert the complete set of mapped class columns.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        values: Validated fields mapped to stored class columns.

    Returns:
        The new class ID.
    """
    return cursor.execute("""
        INSERT INTO dbo.CourseClasses
            (offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
        OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [values[field] for field in _CLASS_FIELDS]).fetchval()


def read_class(cursor, class_id):
    """Join a class to its assigned lecturer on the active write connection.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        The stored class and lecturer name, or None.
    """
    return fetch_one_dict(cursor.execute(_CLASS_SELECT + " WHERE cl.id = ?", class_id))


def patch_class(cursor, class_id, values):
    """Update supplied allowlisted class columns on the locked row.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.
        values: Validated fields mapped to stored class columns.

    Returns:
        The updated columns, or None.
    """
    return update_row(cursor, "CourseClasses", _CLASS_FIELDS, class_id, values)


def delete_course_class(class_id: int) -> bool:
    """Delete a class by primary key, subject to its foreign keys.

    Args:
        class_id: Class primary key.

    Returns:
        True when the class was deleted.
    """
    return delete_row("CourseClasses", class_id)


def list_page(limit, offset, q, archive, is_current, sort="department"):
    """Read the Manager list with optional literal and archive filters.

    Args:
        limit: Page size.
        offset: Rows skipped.
        q: Literal search text, including displayed term code.
        archive: Past or unavailable records, their complement, or all when omitted.
        is_current: Optional term scope.
    Returns:
        Stable page in the requested order with a total.
    """
    conditions = []
    if archive is not None:
        archived = f"(cl.status <> 'Open' OR o.status <> 'Open' OR c.status <> 'Active' OR {PAST_TERM})"
        conditions.append(archived if archive else "NOT " + archived)
    if is_current is not None:
        conditions.append("t.is_current = 1" if is_current else "t.is_current = 0")
    columns = ["cl.class_code", "cl.room", "u.full_name", "c.course_code", "c.title", "d.name", "CONCAT(t.academic_year, t.semester)"]
    query, params = search_rows(_CLASS_SELECT, columns, q, conditions)
    return fetch_page(query, limit, offset, *params, sort="class_" + sort)
