"""SQL Server queries for courses offerings."""

from app.shared.database.rows import fetch_one_dict
from app.shared.repository import delete_row, fetch_all, fetch_one, fetch_page, update_row


_OFFERING_SELECT = """
    SELECT o.id, o.course_id, o.term_id, c.department_id, t.academic_year, t.semester,
           c.course_code, c.title AS course_name, c.description,
           c.credits, d.name AS department_name, c.status AS course_status,
           t.academic_year * 10 + t.semester AS term,
           o.status, (SELECT COUNT(*) FROM dbo.CourseClasses AS cl
                      WHERE cl.offering_id = o.id) AS class_count
    FROM dbo.CourseOfferings AS o
    JOIN dbo.Courses AS c ON c.id = o.course_id
    JOIN dbo.Departments AS d ON d.id = c.department_id
    JOIN dbo.Terms AS t ON t.id = o.term_id
"""


def get_offerings(
    course_code: str | None = None,
    course_title: str | None = None,
    department_name: str | None = None,
    term: str | None = None,
    *, open_only=False,
) -> list[dict]:
    """Find offerings matching every supplied case-insensitive LIKE fragment.

    Args:
        course_code: Part of the catalog code.
        course_title: Part of the catalog title.
        department_name: Part of the managing department name.
        open_only: Restrict registration to active courses and open offerings.
        term: Part of the displayed year and semester code, such as 20261.

    Returns:
        Matching offering details in offering ID order.
    """
    conditions = ["c.status = 'Active'", "o.status = 'Open'"] if open_only else []
    params = []
    for column, value in (
        ("c.course_code", course_code),
        ("c.title", course_title),
        ("d.name", department_name),
    ):
        if value is not None:
            conditions.append(f"LOWER({column}) LIKE LOWER(?)")
            params.append(f"%{value}%")
    if term is not None:
        conditions.append("t.academic_year * 10 + t.semester LIKE ?")
        params.append(f"%{term}%")
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(_OFFERING_SELECT + where + " ORDER BY o.id", *params)


def get_offerings_by_term(term: int, course_name: str | None = None, *, course_id: int | None = None) -> list[dict]:
    """Count each offering's classes in one term, including empty offerings.

    Args:
        term: Term primary key.
        course_name: Optional exact course code used by the existing query.
        course_id: Optional catalog primary key.

    Returns:
        Rows ordered by course code and offering ID.
    """
    where = " WHERE o.term_id = ?"
    params = [term]
    if course_name is not None:
        where += " AND c.course_code = ?"
        params.append(course_name)
    if course_id is not None:
        where += " AND o.course_id = ?"
        params.append(course_id)
    return fetch_all(_OFFERING_SELECT + where + " ORDER BY c.course_code, o.id", *params)


def get_course_offering_by_id(offering_id: int) -> dict | None:
    """Read the offering's course and term references by primary key.

    Args:
        offering_id: Offering primary key.

    Returns:
        The offering row, or None.
    """
    return fetch_one(_OFFERING_SELECT + " WHERE o.id = ?", offering_id)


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


def _read_written_offering(cursor, offering_id: int) -> dict:
    """Read the full offering before the write transaction commits.

    Args:
        cursor: Cursor that inserted or updated the offering.
        offering_id: Primary key of the written record.

    Returns:
        Offering details including the current class count.
    """
    offering = fetch_one_dict(cursor.execute(_OFFERING_SELECT + " WHERE o.id = ?", offering_id))
    if offering is None:
        raise RuntimeError("Written offering could not be read")
    return offering


def insert_offering(cursor, offering_data):
    """Insert an offering for the supplied course and term.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_data: Course ID, term ID and optional offering status.

    Returns:
        The inserted offering with course details, term and class count.
    """
    cursor.execute("""
        INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
        OUTPUT INSERTED.id
        VALUES (?, ?, ?)
    """, offering_data["course_id"], offering_data["term_id"], offering_data.get("status", "Open"))
    return _read_written_offering(cursor, cursor.fetchval())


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
    updated = update_row(cursor, "CourseOfferings", ("course_id", "term_id", "status"), offering_id, changes)
    if updated is None:
        return None
    return _read_written_offering(cursor, offering_id)


def list_page(limit, offset):
    """Read all offerings, including inactive records for the Manager.

    Args:
        limit: Maximum records.
        offset: Records to skip in ID order.

    Returns:
        Page of offerings with a total.
    """
    return fetch_page(_OFFERING_SELECT, limit, offset)
