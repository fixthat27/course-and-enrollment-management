"""SQL Server queries for enrollment."""

from app.shared.database.connection import get_connection
from app.shared.database.rows import fetch_all_dicts

# StudentEnrollments has no direct student/class/course columns, so they are resolved
# through StudentClassRequests -> CourseClasses -> CourseOfferings -> Courses / Terms.
# Students.id and Lecturers.id share their primary key with Users.id.
_BASE_SELECT = """
    SELECT
        se.id,
        se.course_request_id,
        se.class_request_id,
        se.status,
        se.progress_score,
        se.final_score,
        se.letter_grade,
        s.id AS student_id,
        s.student_code,
        u.full_name AS student_name,
        cc.id AS class_id,
        cc.class_code,
        cc.lecturer_id,
        c.id AS course_id,
        c.course_code,
        c.title AS course_title,
        c.credits,
        t.id AS term_id,
        t.academic_year,
        t.semester
    FROM dbo.StudentEnrollments AS se
    INNER JOIN dbo.StudentClassRequests AS scr
        ON se.class_request_id = scr.id
    INNER JOIN dbo.Students AS s
        ON scr.student_id = s.id
    INNER JOIN dbo.Users AS u
        ON s.id = u.id
    INNER JOIN dbo.CourseClasses AS cc
        ON scr.class_id = cc.id
    INNER JOIN dbo.CourseOfferings AS co
        ON cc.offering_id = co.id
    INNER JOIN dbo.Courses AS c
        ON co.course_id = c.id
    INNER JOIN dbo.Terms AS t
        ON co.term_id = t.id
"""


def get_enrollments(
    student_id: int | None = None,
    class_id: int | None = None,
    course_id: int | None = None,
    term_id: int | None = None,
    status: str | None = None,
    lecturer_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """Read enrollments matching all supplied filters, scoped to the assigned lecturer when provided.

    Args:
        student_id: Student primary key.
        class_id: Class primary key.
        course_id: Course primary key.
        term_id: Term primary key.
        status: Exact status filter.
        lecturer_id: Optional ID restricting results to classes taught by this lecturer.
        limit: Maximum number of rows to return.
        offset: Number of matching rows to skip.

    Returns:
        Rows ordered by descending year and semester, then course code and enrollment ID.
    """
    # Only predefined SQL fragments are appended; every value goes through a "?" placeholder.
    optional_filters = [
        ("scr.student_id = ?", student_id),
        ("cc.id = ?", class_id),
        ("c.id = ?", course_id),
        ("t.id = ?", term_id),
        ("se.status = ?", status),
        ("cc.lecturer_id = ?", lecturer_id),
    ]

    conditions = []
    params = []
    for condition, value in optional_filters:
        if value is not None:
            conditions.append(condition)
            params.append(value)

    query = _BASE_SELECT
    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    # se.id is the unique tie-breaker that keeps pagination stable
    query += """
        ORDER BY t.academic_year DESC, t.semester DESC, c.course_code, se.id
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY;
    """
    params.extend([offset, limit])

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(query, *params)
        return fetch_all_dicts(cursor)
    finally:
        connection.close()


def get_enrollment_by_id(enrollment_id: int) -> dict | None:
    """Join an official enrollment to its student, class, course and term by enrollment ID.

    Args:
        enrollment_id: Enrollment primary key.

    Returns:
        The enrollment detail, or None.
    """
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(_BASE_SELECT + " WHERE se.id = ?;", enrollment_id)
        rows = fetch_all_dicts(cursor)
        return rows[0] if rows else None
    finally:
        connection.close()
