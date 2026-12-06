from datetime import time

from app.database.rows import fetch_one_dict
from app.database.transaction import transaction

from ..shared.repository import active_lecturer_id, delete_row, fetch_all, fetch_one, update_row


_CLASS_SELECT = """
    SELECT cl.id, cl.offering_id, cl.class_code, cl.lecturer_id, u.full_name AS lecturer_name,
           cl.room, cl.day_of_week, cl.start_time, cl.end_time, cl.capacity, cl.status
    FROM dbo.CourseClasses AS cl
    LEFT JOIN dbo.Users AS u ON u.id = cl.lecturer_id
"""
_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def get_classes_by_offering_id(offering_id: int) -> list[dict]:
    """Read an offering's class schedule and lecturer names, ordered by weekday and time."""
    return fetch_all(_CLASS_SELECT + """
        WHERE cl.offering_id = ? ORDER BY cl.day_of_week, cl.start_time, cl.id
    """, offering_id)


def _class_detail(record: dict) -> dict:
    """Translate a stored schedule into the field names and types of the existing API."""
    return {
        "id": record["id"],
        "course_offering_id": record["offering_id"],
        "class_code": record["class_code"],
        "lecturer": record["lecturer_name"],
        "room": record["room"],
        "day_of_week": _WEEKDAYS[record["day_of_week"] - 1],
        "start_time": record["start_time"].isoformat(),
        "end_time": record["end_time"].isoformat(),
        "capacity": record["capacity"],
        "status": {"Open": "Active", "Closed": "Inactive"}.get(record["status"], record["status"]),
    }


def get_course_class_by_id(class_id: int) -> dict | None:
    """Find one class and present its assigned lecturer and weekly schedule."""
    record = fetch_one(_CLASS_SELECT + " WHERE cl.id = ?", class_id)
    return _class_detail(record) if record else None


def _check_assignment(cursor, offering_id: int, lecturer_id: int) -> None:
    """Require a lecturer-course participation for the target offering in this transaction."""
    eligible = cursor.execute("""
        SELECT 1 FROM dbo.CourseOfferings AS o WITH (HOLDLOCK)
        JOIN dbo.LecturersCourseParticipations AS p WITH (HOLDLOCK) ON p.course_id = o.course_id
        JOIN dbo.Users AS u WITH (HOLDLOCK) ON u.id = p.lecturer_id
        WHERE o.id = ? AND p.lecturer_id = ? AND UPPER(u.status) = 'ACTIVE' AND UPPER(u.role) = 'LECTURER'
    """, offering_id, lecturer_id).fetchone()
    if eligible is None:
        raise ValueError("Assignment requires an active lecturer participating in the course for this offering")


_CLASS_FIELDS = (
    "offering_id", "class_code", "lecturer_id", "room", "day_of_week",
    "start_time", "end_time", "capacity", "status",
)


def _class_values(cursor, data: dict) -> dict:
    """Map supplied API fields to the SQL columns; preserve omitted PATCH fields."""
    values = dict(data)
    if "course_offering_id" in values:
        values["offering_id"] = values.pop("course_offering_id")
    if "lecturer" in values:
        values["lecturer_id"] = active_lecturer_id(cursor, values.pop("lecturer"))
    if "day_of_week" in values:
        values["day_of_week"] = _WEEKDAYS.index(values["day_of_week"]) + 1
    if "status" in values:
        values["status"] = {"Active": "Open", "Inactive": "Closed"}[values["status"]]
    return values


def _read_class_detail(cursor, class_id: int) -> dict:
    """Read back a class and its assigned lecturer on the command's connection."""
    return _class_detail(fetch_one_dict(cursor.execute(_CLASS_SELECT + " WHERE cl.id = ?", class_id)))


def create_course_class(class_data: dict) -> dict:
    """Insert a class only if its assigned lecturer is active and participates in the course."""
    with transaction() as connection:
        cursor = connection.cursor()
        values = _class_values(cursor, class_data)
        _check_assignment(cursor, values["offering_id"], values["lecturer_id"])
        class_id = cursor.execute("""
            INSERT INTO dbo.CourseClasses
                (offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
            OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [values[field] for field in _CLASS_FIELDS]).fetchval()
        return _read_class_detail(cursor, class_id)


def _check_class_changes(cursor, class_id: int, current, values: dict) -> None:
    """Check assignment, schedule and capacity while the class row is locked."""
    offering_id = values.get("offering_id", current.offering_id)
    lecturer_id = values.get("lecturer_id", current.lecturer_id)
    if offering_id != current.offering_id:
        if cursor.execute("""
            SELECT TOP (1) id FROM dbo.StudentClassRequests WITH (HOLDLOCK) WHERE class_id = ?
        """, class_id).fetchone():
            raise ValueError("Cannot move a class that has student requests")
    start = time.fromisoformat(values["start_time"]) if "start_time" in values else current.start_time
    end = time.fromisoformat(values["end_time"]) if "end_time" in values else current.end_time
    if start >= end:
        raise ValueError("end_time must be later than start_time")

    if offering_id != current.offering_id or lecturer_id != current.lecturer_id:
        _check_assignment(cursor, offering_id, lecturer_id)
    reducing_capacity = values.get("capacity", current.capacity) < current.capacity
    if reducing_capacity or lecturer_id != current.lecturer_id:
        enrollment_rows = cursor.execute("""
            SELECT COUNT_BIG(*) FROM dbo.StudentClassRequests AS r WITH (HOLDLOCK)
            JOIN dbo.StudentEnrollments AS e WITH (HOLDLOCK) ON e.class_request_id = r.id
            WHERE r.class_id = ?
        """, class_id).fetchval()
        if enrollment_rows and lecturer_id != current.lecturer_id:
            raise ValueError("Cannot change the lecturer of a class with enrollments")
        # Counting all records gives an upper bound without assigning seat semantics to a status.
        if reducing_capacity and values["capacity"] < enrollment_rows:
            raise ValueError(
                "Cannot verify this reduction until enrollment statuses that occupy seats are defined"
            )


def update_course_class(class_id: int, changes: dict) -> dict | None:
    """Patch a locked class, checking its dependent rows before changing relationships."""
    with transaction() as connection:
        cursor = connection.cursor()
        current = cursor.execute("""
            SELECT offering_id, lecturer_id, capacity, start_time, end_time
            FROM dbo.CourseClasses WITH (UPDLOCK, HOLDLOCK) WHERE id = ?
        """, class_id).fetchone()
        if current is None:
            return None
        values = _class_values(cursor, changes)
        _check_class_changes(cursor, class_id, current, values)
        update_row(cursor, "CourseClasses", _CLASS_FIELDS, class_id, values)
        return _read_class_detail(cursor, class_id)


def delete_course_class(class_id: int) -> bool:
    """Delete a class if no student request references it."""
    return delete_row("CourseClasses", class_id)
