from app.database.rows import fetch_one_dict
from app.database.transaction import transaction

from ..shared.repository import active_lecturer_id, fetch_one


_PARTICIPATION_SELECT = """
    SELECT p.id, u.full_name AS lecturer, c.id AS course_id, c.title AS course_name
    FROM dbo.LecturersCourseParticipations AS p
    JOIN dbo.Users AS u ON u.id = p.lecturer_id
    JOIN dbo.Courses AS c ON c.id = p.course_id
"""


def _participation_detail(record: dict) -> dict:
    """Represent one junction-table row in the API's existing list-shaped fields."""
    return {
        "id": record["id"],
        "lecturer": record["lecturer"],
        "course_id": [str(record["course_id"])],
        "course_name": [record["course_name"]],
    }


def get_lecturer_course_participation_by_id(participation_id: int) -> dict | None:
    """Read one participation, deriving the lecturer and course names from their IDs."""
    record = fetch_one(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id)
    return _participation_detail(record) if record else None


def _course_ids(cursor, data: dict) -> list[int]:
    """Resolve each submitted ID/title pair against the catalog in request order."""
    course_ids = []
    for raw_id, title in zip(data["course_id"], data["course_name"], strict=True):
        course_id = int(raw_id)
        record = cursor.execute(
            "SELECT title FROM dbo.Courses WITH (HOLDLOCK) WHERE id = ?", course_id
        ).fetchone()
        if record is None or record.title != title:
            raise ValueError("Course ID and name do not match the catalog")
        course_ids.append(course_id)
    return course_ids


def create_lecturer_course_participation(participation_data: dict) -> dict:
    """Insert the entire list atomically; the response ID identifies its first pair."""
    with transaction() as connection:
        cursor = connection.cursor()
        lecturer_id = active_lecturer_id(cursor, participation_data["lecturer"])
        course_ids = _course_ids(cursor, participation_data)
        first_id = None
        for course_id in course_ids:
            pair_id = cursor.execute("""
                INSERT INTO dbo.LecturersCourseParticipations (lecturer_id, course_id)
                OUTPUT INSERTED.id VALUES (?, ?)
            """, lecturer_id, course_id).fetchval()
            if first_id is None:
                first_id = pair_id
        first = fetch_one_dict(cursor.execute(_PARTICIPATION_SELECT + " WHERE p.id = ?", first_id))
        return {
            "id": first_id, "lecturer": first["lecturer"],
            "course_id": [str(course_id) for course_id in course_ids],
            "course_name": participation_data["course_name"],
        }


def update_lecturer_course_participation(participation_id: int, changes: dict) -> dict | None:
    """Update only the identified pair, preserving any pair used by a class."""
    if len(changes["course_id"]) != 1 or len(changes["course_name"]) != 1:
        raise ValueError("A participation update must identify exactly one course")
    with transaction() as connection:
        cursor = connection.cursor()
        current = _lock_participation(cursor, participation_id)
        if current is None:
            return None
        lecturer_id = active_lecturer_id(cursor, changes["lecturer"])
        course_id = _course_ids(cursor, changes)[0]
        if (lecturer_id, course_id) != (current.lecturer_id, current.course_id):
            _check_participation_unused(cursor, current.lecturer_id, current.course_id)
            cursor.execute("""
                UPDATE dbo.LecturersCourseParticipations SET lecturer_id = ?, course_id = ? WHERE id = ?
            """, lecturer_id, course_id, participation_id)
        record = fetch_one_dict(cursor.execute(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id))
        return _participation_detail(record)


def _check_participation_unused(cursor, lecturer_id: int, course_id: int) -> None:
    """Protect an existing lecturer-course pair while checking for assigned classes."""
    assigned = cursor.execute("""
        SELECT TOP (1) cl.id FROM dbo.CourseOfferings AS o WITH (HOLDLOCK)
        JOIN dbo.CourseClasses AS cl WITH (HOLDLOCK) ON cl.offering_id = o.id
        WHERE o.course_id = ? AND cl.lecturer_id = ?
    """, course_id, lecturer_id).fetchone()
    if assigned is not None:
        raise ValueError("Participation is in use by an assigned class")


def _lock_participation(cursor, participation_id: int):
    """Lock the relationship before checking or modifying an assignment dependency."""
    return cursor.execute("""
        SELECT lecturer_id, course_id FROM dbo.LecturersCourseParticipations WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ?
    """, participation_id).fetchone()


def delete_lecturer_course_participation(participation_id: int) -> bool:
    """Remove an unused lecturer-course relationship in a single transaction."""
    with transaction() as connection:
        cursor = connection.cursor()
        current = _lock_participation(cursor, participation_id)
        if current is None:
            return False
        _check_participation_unused(cursor, current.lecturer_id, current.course_id)
        cursor.execute("DELETE FROM dbo.LecturersCourseParticipations WHERE id = ?", participation_id)
        return True
