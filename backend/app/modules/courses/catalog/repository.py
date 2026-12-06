from contextlib import closing

from app.database.rows import fetch_all_dicts, fetch_one_dict
from app.database.transaction import transaction

from ..shared import repository as shared_repository
from ..shared.repository import delete_row, fetch_all, fetch_one, lecturer_by_name, update_row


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
    course_code: str | None = None, course_title: str | None = None, department_name: str | None = None, lecturer_name: str | None = None,
) -> list[dict]:
    """Search catalog entries by course code, title, department, and lecturer participation."""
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
    """List catalog records with the given status."""
    return fetch_all(_COURSE_SELECT + " WHERE UPPER(c.status) = UPPER(?) ORDER BY c.id", status)


# ============================================
# CRUD operations for a course catalog entry
# ============================================
def get_course_by_id(course_id: int) -> dict | None:
    """Find a catalog record by its primary key."""
    return fetch_one(_COURSE_SELECT + " WHERE c.id = ?", course_id)

def create_course(course_data: dict) -> dict:
    """Insert a catalog entry and return the exact row written."""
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
    """Patch catalog fields, including an explicitly cleared description."""
    with transaction() as connection:
        return update_row(connection.cursor(), "Courses", _COURSE_FIELDS, course_id, changes)


def delete_course(course_id: int) -> bool:
    """Delete a catalog entry if it has no dependent records."""
    return delete_row("Courses", course_id)

