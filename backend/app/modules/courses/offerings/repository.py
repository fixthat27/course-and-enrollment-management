from app.database.rows import fetch_one_dict
from app.database.transaction import transaction

from ..shared.repository import delete_row, fetch_all, fetch_one, update_row


_OFFERING_SELECT = """SELECT id, course_id, term_id, status FROM dbo.CourseOfferings"""

# ==============================
# List course offerings
# ==============================
def get_all_course_offerings() -> list[dict]:
    """List offerings across all terms."""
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
    """List offerings with their class counts, including offerings with zero classes."""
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

# ========================================
# CRUD operations for a course offering
# ========================================
def get_course_offering_by_id(offering_id: int) -> dict | None:
    """Find a course offering by primary key."""
    return fetch_one(_OFFERING_SELECT + " WHERE id = ?", offering_id)


def create_course_offering(offering_data: dict) -> dict:
    """Create an offering while holding the parent course's status stable."""
    with transaction() as connection:
        cursor = connection.cursor()
        course = cursor.execute(
            "SELECT status FROM dbo.Courses WITH (HOLDLOCK) WHERE id = ?", offering_data["course_id"]
        ).fetchone()
        if course is None:
            raise ValueError("Course not found")
        if course.status.casefold() != "active":
            raise ValueError("Only active courses can have new offerings")
        cursor.execute("""
            INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
            OUTPUT INSERTED.id, INSERTED.course_id, INSERTED.term_id, INSERTED.status
            VALUES (?, ?, ?)
        """, offering_data["course_id"], offering_data["term_id"], offering_data.get("status", "Open"))
        return fetch_one_dict(cursor)


def update_course_offering(offering_id: int, changes: dict) -> dict | None:
    """Keep the course and term fixed once the offering has classes or requests."""
    with transaction() as connection:
        cursor = connection.cursor()
        current = cursor.execute("""
            SELECT course_id, term_id FROM dbo.CourseOfferings WITH (UPDLOCK, HOLDLOCK)
            WHERE id = ?
        """, offering_id).fetchone()
        if current is None:
            return None
        course_changed = changes.get("course_id", current.course_id) != current.course_id
        term_changed = changes.get("term_id", current.term_id) != current.term_id
        if course_changed or term_changed:
            in_use = cursor.execute("""
                SELECT 1 WHERE EXISTS (
                    SELECT 1 FROM dbo.CourseClasses WITH (HOLDLOCK) WHERE offering_id = ?
                ) OR EXISTS (
                    SELECT 1 FROM dbo.StudentCourseRequests WITH (HOLDLOCK) WHERE offering_id = ?
                )
            """, offering_id, offering_id).fetchone()
            if in_use:
                raise ValueError("Cannot change the course or term of an offering in use")
        return update_row(cursor, "CourseOfferings", ("course_id", "term_id", "status"), offering_id, changes)


def delete_course_offering(offering_id: int) -> bool:
    """Delete an offering if it has no classes or student requests."""
    return delete_row("CourseOfferings", offering_id)
