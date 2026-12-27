"""SQL Server queries for courses catalog."""

from ..utils import literal_pattern, search_rows
from app.shared.database.rows import fetch_one_dict
from app.shared.database.transaction import transaction_cursor
from app.shared.repository import delete_row, fetch_all, fetch_one, fetch_page, list_order, update_row


_COURSE_FIELDS = ("course_code", "title", "description", "credits", "department_id", "status")
_COURSE_SQL = """
    SELECT
        c.id,
        c.course_code,
        c.title,
        c.department_id,
        d.name AS department_name,
        c.description,
        c.credits,
        c.status, c.progress_weight, c.final_weight,
        CAST(1 AS bit) AS weights_locked
    FROM dbo.Courses AS c {course_lock}
        JOIN dbo.Departments AS d ON c.department_id = d.id
    """
_COURSE_SELECT = _COURSE_SQL.format(course_lock="")
_LOCKED_COURSE = _COURSE_SQL.format(course_lock="WITH (UPDLOCK, HOLDLOCK)")


def get_all_courses(
    course_code: str | None = None,
    course_title: str | None = None,
    department_name: str | None = None,
    *, active_only=False, q=None, department_id=None, sort="department",
) -> list[dict]:
    """Search code, title and department with LIKE.

    Args:
        course_code: Optional course code LIKE pattern fragment.
        course_title: Optional title LIKE pattern fragment.
        department_name: Optional department name LIKE pattern fragment.
        active_only: Hide inactive courses during registration.
        q: Course code or title fragment.
        department_id: Optional exact department.

    Returns:
        Matching catalog rows in the requested order.
    """
    conditions = ["c.status = 'Active'"] if active_only else []
    params = []
    if q:
        conditions.append("(LOWER(c.course_code) LIKE LOWER(?) OR LOWER(c.title) LIKE LOWER(?))")
        params.extend([literal_pattern(q), literal_pattern(q)])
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
            params.append(literal_pattern(value))
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(_COURSE_SELECT + where + " ORDER BY " + list_order("catalog", sort), *params)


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
            INSERT INTO dbo.Courses (course_code, title, description, credits, department_id, status, progress_weight, final_weight)
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, course_data["course_code"], course_data["title"], course_data.get("description"),
            course_data["credits"], course_data["department_id"], course_data.get("status", "Active"),
            course_data["progress_weight"], course_data["final_weight"])
        return _read_written_course(cursor, cursor.fetchval())


def lock_course(cursor, course_id):
    """Lock the course while comparing immutable weights.

    Args:
        cursor: Active transaction cursor.
        course_id: Catalog primary key.
    Returns:
        Current course or None.
    """
    return fetch_one_dict(cursor.execute(_LOCKED_COURSE + " WHERE c.id = ?", course_id))


def update_course(cursor, course_id, changes):
    """Update a locked course.

    Args:
        cursor: Caller transaction cursor.
        course_id: Catalog key.
        changes: Validated patch.
    Returns:
        Persisted course.
    """
    update_row(cursor, "Courses", _COURSE_FIELDS, course_id, changes)
    return _read_written_course(cursor, course_id)


def delete_course(course_id: int) -> bool:
    """Delete the catalog row identified by its primary key.

    Args:
        course_id: Course primary key.

    Returns:
        True when the course was deleted.
    """
    return delete_row("Courses", course_id)


def list_page(limit, offset, q, inactive_only, sort="department"):
    """Read the Manager catalog.

    Args:
        limit: Page size.
        offset: Number to skip.
        q: Literal code, title or department.
        inactive_only: Restrict to the archive.
    Returns:
        Page in the requested order.
    """
    conditions = []
    if inactive_only is not None:
        conditions.append("c.status = 'Inactive'" if inactive_only else "c.status = 'Active'")
    query, params = search_rows(_COURSE_SELECT, ["c.course_code", "c.title", "d.name"], q, conditions)
    return fetch_page(query, limit, offset, *params, sort="catalog_" + sort)


def eligible_lecturers(course_id, limit, offset, sort="department"):
    """Read Q05 contacts through the eligibility function.

    Args:
        course_id: Catalog key.
        limit: Page size.
        offset: Number to skip.
    Returns:
        Page in the requested order.
    """
    return fetch_page("SELECT * FROM dbo.fn_GetEligibleLecturers(?)", limit, offset, course_id, sort="lecturer_" + sort)
