"""SQL Server queries for courses catalog."""

from app.shared.database.rows import fetch_one_dict
from app.shared.database.transaction import transaction_cursor
from app.shared.repository import delete_row, fetch_all, fetch_one, fetch_page, update_row


_COURSE_FIELDS = ("course_code", "title", "description", "credits", "department_id", "status")
_COURSE_SELECT = """
    SELECT
        c.id,
        c.course_code,
        c.title,
        c.department_id,
        d.name AS department_name,
        c.description,
        c.credits,
        c.status
    FROM dbo.Courses AS c
        JOIN dbo.Departments AS d ON c.department_id = d.id
    """


def get_all_courses(
    course_code: str | None = None,
    course_title: str | None = None,
    department_name: str | None = None,
    lecturer_name: str | None = None,
    *, active_only=False, q=None, department_id=None,
) -> list[dict]:
    """Search code, title and department with LIKE and apply the optional participation predicate.

    Args:
        course_code: Optional course code LIKE pattern fragment.
        course_title: Optional title LIKE pattern fragment.
        department_name: Optional department name LIKE pattern fragment.
        lecturer_name: Exact lecturer name.
        active_only: Hide inactive courses during registration.
        q: Course code or title fragment.
        department_id: Optional exact department.

    Returns:
        Matching catalog rows ordered by course ID.
    """
    conditions = ["c.status = 'Active'"] if active_only else []
    params = []
    if q:
        conditions.append("(LOWER(c.course_code) LIKE LOWER(?) OR LOWER(c.title) LIKE LOWER(?))")
        params.extend([f"%{q}%", f"%{q}%"])
    if department_id is not None:
        conditions.append("c.department_id = ?")
        params.append(department_id)
    for column, value in (
        ("c.course_code", course_code),
        ("c.title", course_title),
        ("d.name", department_name),
    ):
        if value is not None:
            conditions.append(f"LOWER({column}) LIKE LOWER(?)")
            params.append(f"%{value}%")
    if lecturer_name is not None:
        conditions.append("""
            EXISTS (
                SELECT 1
                    FROM dbo.LecturersCourseParticipations AS p
                        JOIN dbo.Lecturers AS l ON p.lecturer_id = l.id
                        JOIN dbo.Users AS u ON l.id = u.id
                    WHERE c.id = p.course_id
                        AND u.role = 'Lecturer'
                        AND u.full_name = ?
            )"""
        )
        params.append(lecturer_name)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(_COURSE_SELECT + where + " ORDER BY c.id", *params)


def get_courses_by_status(status: str) -> list[dict]:
    """Filter catalog rows by case-insensitive course status.

    Args:
        status: Course status compared without case sensitivity.

    Returns:
        Matching catalog rows ordered by course ID.
    """
    return fetch_all(_COURSE_SELECT + " WHERE UPPER(c.status) = UPPER(?) ORDER BY c.id", status)


def get_course_by_id(course_id: int) -> dict | None:
    """Join a catalog entry to its department by course ID.

    Args:
        course_id: Course primary key.

    Returns:
        A catalog dictionary with department name, or None.
    """
    return fetch_one(_COURSE_SELECT + " WHERE c.id = ?", course_id)


def get_course_by_code(course_code: str) -> dict | None:
    """Find a catalog entry by its unique course code.

    Args:
        course_code: Exact course code to look up.

    Returns:
        The catalog entry with its department name, or None.
    """
    return fetch_one(_COURSE_SELECT + " WHERE c.course_code = ?", course_code)


def _read_written_course(cursor, course_id: int) -> dict:
    """Read the course and its department before committing the write.

    Args:
        cursor: Cursor for the active write transaction.
        course_id: ID of the inserted or updated course.

    Returns:
        The complete catalog response, including its department name.
    """
    course = fetch_one_dict(cursor.execute(_COURSE_SELECT + " WHERE c.id = ?", course_id))
    if course is None:
        raise RuntimeError("Written course could not be read")
    return course


def create_course(course_data: dict) -> dict:
    """Insert a catalog entry with its department reference.

    Args:
        course_data: Course code, title, description, credits, department reference and status.

    Returns:
        The inserted catalog entry including its department name.
    """
    with transaction_cursor() as cursor:
        cursor.execute("""
            INSERT INTO dbo.Courses (course_code, title, description, credits, department_id, status)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?)
        """, course_data["course_code"], course_data["title"], course_data.get("description"),
            course_data["credits"], course_data["department_id"], course_data.get("status", "Active"))
        return _read_written_course(cursor, cursor.fetchval())


def update_course(course_id: int, changes: dict) -> dict | None:
    """Patch supplied catalog fields by primary key.

    Args:
        course_id: Course primary key.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        The updated catalog entry including its department name, or None if the ID is missing.
    """
    with transaction_cursor() as cursor:
        updated = update_row(cursor, "Courses", _COURSE_FIELDS, course_id, changes)
        if updated is None:
            return None
        return _read_written_course(cursor, course_id)


def delete_course(course_id: int) -> bool:
    """Delete the catalog row identified by its primary key.

    Args:
        course_id: Course primary key.

    Returns:
        True when the course was deleted.
    """
    return delete_row("Courses", course_id)


def list_page(limit, offset):
    """Read all courses, including inactive records for the Manager.

    Args:
        limit: Maximum records.
        offset: Records to skip in ID order.

    Returns:
        Page of courses with a total.
    """
    return fetch_page(_COURSE_SELECT, limit, offset)
