"""SQL Server queries for courses participation."""

from app.shared.database.rows import fetch_one_dict
from app.shared.repository import fetch_one, fetch_page


_PARTICIPATION_SELECT = """
    SELECT p.id, u.full_name AS lecturer, c.id AS course_id, c.title AS course_name
    FROM dbo.LecturersCourseParticipations AS p
    JOIN dbo.Users AS u ON u.id = p.lecturer_id
    JOIN dbo.Courses AS c ON c.id = p.course_id
"""


def get_lecturer_course_participation_by_id(participation_id: int) -> dict | None:
    """Join a participation row to its lecturer name and course title.

    Args:
        participation_id: Participation primary key.

    Returns:
        The raw pair with its row ID, or None.
    """
    return fetch_one(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id)


def get_course_title(cursor, course_id):
    """Hold the course row while verifying a submitted ID and title.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_id: Course primary key.

    Returns:
        The stored title row, or None.
    """
    return cursor.execute(
        "SELECT title FROM dbo.Courses WITH (HOLDLOCK) WHERE id = ?", course_id
    ).fetchone()


def insert_participation(cursor, lecturer_id, course_id):
    """Insert a lecturer-course pair on the batch transaction's cursor.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        lecturer_id: Lecturer primary key.
        course_id: Course primary key.

    Returns:
        The inserted participation ID.
    """
    return cursor.execute("""
        INSERT INTO dbo.LecturersCourseParticipations (lecturer_id, course_id)
        OUTPUT INSERTED.id VALUES (?, ?)
    """, lecturer_id, course_id).fetchval()


def read_participation(cursor, participation_id):
    """Read back lecturer and course details using the command connection.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        participation_id: Participation primary key.

    Returns:
        The joined participation, or None.
    """
    return fetch_one_dict(cursor.execute(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id))


def patch_participation(cursor, lecturer_id, course_id, participation_id):
    """Replace both keys on the identified participation row.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        lecturer_id: Lecturer primary key.
        course_id: Course primary key.
        participation_id: Participation primary key.

    Returns:
        None.
    """
    cursor.execute("""
        UPDATE dbo.LecturersCourseParticipations SET lecturer_id = ?, course_id = ? WHERE id = ?
    """, lecturer_id, course_id, participation_id)


def has_assigned_class(cursor, lecturer_id, course_id):
    """Check classes using this lecturer-course pair under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        lecturer_id: Lecturer primary key.
        course_id: Course primary key.

    Returns:
        True when at least one assigned class exists.
    """
    return cursor.execute("""
        SELECT TOP (1) cl.id FROM dbo.CourseOfferings AS o WITH (HOLDLOCK)
        JOIN dbo.CourseClasses AS cl WITH (HOLDLOCK) ON cl.offering_id = o.id
        WHERE o.course_id = ? AND cl.lecturer_id = ?
    """, course_id, lecturer_id).fetchone() is not None


def lock_participation(cursor, participation_id: int):
    """Hold the existing participation row for update.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        participation_id: Participation primary key.

    Returns:
        The lecturer and course IDs, or None.
    """
    return cursor.execute("""
        SELECT lecturer_id, course_id FROM dbo.LecturersCourseParticipations WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ?
    """, participation_id).fetchone()


def delete_participation(cursor, participation_id):
    """Delete the identified participation on the active transaction.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        participation_id: Participation primary key.

    Returns:
        None.
    """
    cursor.execute("DELETE FROM dbo.LecturersCourseParticipations WHERE id = ?", participation_id)


def course_lecturers(course_id, limit, offset, sort="department"):
    """List participations with account eligibility, including inactive lecturers.

    Args:
        course_id: Catalog ID.
        limit: Maximum records.
        offset: Participations to skip in the requested order.

    Returns:
        Page of lecturers for the course.
    """
    return fetch_page("""
        SELECT p.id, p.id AS participation_id, p.lecturer_id, l.lecturer_code, u.full_name,
               d.name AS department_name, u.status AS account_status,
               CAST(CASE WHEN UPPER(u.status) = 'ACTIVE' AND UPPER(u.role) = 'LECTURER'
                         THEN 1 ELSE 0 END AS bit) AS eligible
        FROM dbo.LecturersCourseParticipations p
        JOIN dbo.Lecturers l ON l.id = p.lecturer_id
        JOIN dbo.Users u ON u.id = l.id
        LEFT JOIN dbo.Departments d ON d.id = l.department_id
        WHERE p.course_id = ?
    """, limit, offset, course_id, sort="lecturer_" + sort)


def lock_pair(cursor, course_id, lecturer_id):
    """Serialize removal with assignment for a given lecturer and course.

    Args:
        cursor: Command cursor.
        course_id: Catalog ID.
        lecturer_id: Lecturer primary key.

    Returns:
        Participation ID or None.
    """
    return cursor.execute("""
        SELECT id FROM dbo.LecturersCourseParticipations WITH (UPDLOCK, HOLDLOCK)
        WHERE course_id = ? AND lecturer_id = ?
    """, course_id, lecturer_id).fetchval()
