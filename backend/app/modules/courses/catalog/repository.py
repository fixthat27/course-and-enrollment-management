"""SQL Server queries for courses catalog."""

from app.shared.database.rows import fetch_one_dict
from app.shared.database.transaction import transaction
from app.shared.repository import delete_row, fetch_all, fetch_one, update_row


_COURSE_FIELDS = ("course_code", "title", "description", "credits", "department_name", "status")
_COURSE_SELECT = """
    SELECT
        c.id,
        c.course_code,
        c.title,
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
) -> list[dict]:
    """Search code, title and department with LIKE and apply the optional participation predicate.

    Args:
        course_code: Optional course code LIKE pattern fragment.
        course_title: Optional title LIKE pattern fragment.
        department_name: Optional department name LIKE pattern fragment.
        lecturer_name: Optional value bound to the existing lecturer_id predicate.

    Returns:
        Matching catalog rows ordered by course ID.
    """
    conditions = []
    params = []
    if course_code is not None:
        conditions.append("c.course_code LIKE ?")
        params.append(f"%{course_code}%")
    if course_title is not None:
        conditions.append("c.title LIKE ?")
        params.append(f"%{course_title}%")
    if department_name is not None:
        conditions.append("d.name LIKE ?")
        params.append(f"%{department_name}%")
    if lecturer_name is not None:
        conditions.append("""
            EXISTS (
                SELECT 1
                    FROM dbo.LecturersCourseParticipations AS p
                    WHERE p.course_id = c.id
                        AND p.lecturer_id = ?
            )"""
        )
        params.append(lecturer_name)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(_COURSE_SELECT + where + " ORDER BY c.id", *params)

# Only able to view when the role is Manager
# TODO: CHECK administrator role for this function and implement on service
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

def create_course(course_data: dict) -> dict:
    """Insert a catalog entry with its department reference.

    Args:
        course_data: Course code, title, description, credits, department reference and status.

    Returns:
        Inserted columns including the course ID and department ID.
    """
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Courses (course_code, title, description, credits, department_id, status)
            OUTPUT INSERTED.id, INSERTED.course_code, INSERTED.title, INSERTED.description,
                   INSERTED.credits, INSERTED.department_id, INSERTED.status
            VALUES (?, ?, ?, ?, ?, ?)
        """, course_data["course_code"], course_data["title"], course_data.get("description"),
            course_data["credits"], course_data.get("department_id", 1), course_data.get("status", "Active"))
        return fetch_one_dict(cursor)


def update_course(course_id: int, changes: dict) -> dict | None:
    """Patch supplied catalog fields by primary key.

    Args:
        course_id: Course primary key.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        Updated columns from OUTPUT, or None.
    """
    with transaction() as connection:
        return update_row(connection.cursor(), "Courses", _COURSE_FIELDS, course_id, changes)


def delete_course(course_id: int) -> bool:
    """Delete the catalog row identified by its primary key.

    Args:
        course_id: Course primary key.

    Returns:
        True when the course was deleted.
    """
    return delete_row("Courses", course_id)
