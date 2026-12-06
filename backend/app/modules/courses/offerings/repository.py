"""SQL Server queries for courses offerings."""

from app.shared.database.rows import fetch_one_dict
from app.shared.repository import delete_row, fetch_all, fetch_one, update_row


_OFFERING_SELECT = """SELECT id, course_id, term_id, status FROM dbo.CourseOfferings"""


def get_all_course_offerings() -> list[dict]:
    """Join offerings to their catalog entries and academic terms.

    Args:
        None.

    Returns:
        Rows with course code, title, encoded term and status in offering ID order.
    """
    return fetch_all("""
        SELECT
            co.id,
            c.course_code,
            c.title AS course_name,
            t.academic_year * 10 + t.semester AS term,
            co.status
        FROM CourseOfferings co
            JOIN Courses c ON co.course_id = c.id
            JOIN Terms t ON co.term_id = t.id
        ORDER BY co.id"""
    )


def get_offerings_by_term(term: int, course_name: str | None = None) -> list[dict]:
    """Count each offering's classes in one term, including empty offerings.

    Args:
        term: Term primary key.
        course_name: Optional exact course code used by the existing query.

    Returns:
        Rows ordered by course code and offering ID.
    """
    course_filter = "AND c.course_code = ?" if course_name is not None else ""
    params = (term, course_name) if course_name is not None else (term,)
    return fetch_all(f"""
        SELECT o.id, o.course_id, c.course_code, c.title, c.credits, o.term_id, o.status,
               COUNT(cl.id) AS class_count
        FROM dbo.CourseOfferings AS o
        JOIN dbo.Courses AS c ON c.id = o.course_id
        LEFT JOIN dbo.CourseClasses AS cl ON cl.offering_id = o.id
        WHERE o.term_id = ? {course_filter}
        GROUP BY o.id, o.course_id, c.course_code, c.title, c.credits, o.term_id, o.status
        ORDER BY c.course_code, o.id
    """, *params)


def get_course_offering_by_id(offering_id: int) -> dict | None:
    """Read the offering's course and term references by primary key.

    Args:
        offering_id: Offering primary key.

    Returns:
        The offering row, or None.
    """
    return fetch_one(_OFFERING_SELECT + " WHERE id = ?", offering_id)


def delete_course_offering(offering_id: int) -> bool:
    """Delete a course offering by primary key.

    Args:
        offering_id: Offering primary key.

    Returns:
        True when the offering was deleted.
    """
    return delete_row("CourseOfferings", offering_id)


def get_course_status(cursor, course_id):
    """Hold the parent course status through offering creation.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_id: Course primary key.

    Returns:
        A row containing status, or None.
    """
    return cursor.execute(
        "SELECT status FROM dbo.Courses WITH (HOLDLOCK) WHERE id = ?", course_id
    ).fetchone()


def insert_offering(cursor, offering_data):
    """Insert an offering for the supplied course and term.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_data: Course ID, term ID and optional offering status.

    Returns:
        The inserted ID, course ID, term ID and status.
    """
    return fetch_one_dict(cursor.execute("""
        INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
        OUTPUT INSERTED.id, INSERTED.course_id, INSERTED.term_id, INSERTED.status
        VALUES (?, ?, ?)
    """, offering_data["course_id"], offering_data["term_id"], offering_data.get("status", "Open")))


def lock_offering(cursor, offering_id):
    """Hold the offering row for update before changing its relationships.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_id: Offering primary key.

    Returns:
        The existing course and term references, or None.
    """
    return cursor.execute("""
        SELECT course_id, term_id FROM dbo.CourseOfferings WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ?
    """, offering_id).fetchone()


def has_dependents(cursor, offering_id):
    """Check both classes and student requests for the offering under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_id: Offering primary key.

    Returns:
        True when either relationship exists.
    """
    return cursor.execute("""
        SELECT 1 WHERE EXISTS (
            SELECT 1 FROM dbo.CourseClasses WITH (HOLDLOCK) WHERE offering_id = ?
        ) OR EXISTS (
            SELECT 1 FROM dbo.StudentCourseRequests WITH (HOLDLOCK) WHERE offering_id = ?
        )
    """, offering_id, offering_id).fetchone() is not None


def patch_offering(cursor, offering_id, changes):
    """Update supplied course, term or status columns by offering ID.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_id: Offering primary key.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        The updated offering row, or None.
    """
    return update_row(cursor, "CourseOfferings", ("course_id", "term_id", "status"), offering_id, changes)
