"""Parameterized SQL Server queries and transactions for the course module."""

from contextlib import closing
from datetime import time

from app.database.connection import get_connection
from app.database.transaction import transaction


def _rows(cursor) -> list[dict]:
    """Map a result set to dictionaries using its selected column names."""
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _row(cursor) -> dict | None:
    """Map a single result row, returning None when the record is absent."""
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(zip((column[0] for column in cursor.description), row))


def _fetch_all(sql: str, *params) -> list[dict]:
    """Execute a read-only query with positional ODBC parameters."""
    with closing(get_connection()) as connection:
        return _rows(connection.cursor().execute(sql, params))


def _fetch_one(sql: str, *params) -> dict | None:
    """Read a single record on a short-lived connection."""
    with closing(get_connection()) as connection:
        return _row(connection.cursor().execute(sql, params))


def _update(cursor, table, fields, record_id, changes):
    """Update allowlisted columns and return the row written by this statement."""
    columns = [field for field in fields if field in changes]
    if not columns:
        raise ValueError("No fields provided for update")
    assignments = ", ".join(f"{field} = ?" for field in columns)
    projection = ", ".join(f"INSERTED.{field}" for field in ("id", *fields))
    return _row(cursor.execute(
        f"UPDATE dbo.{table} SET {assignments} OUTPUT {projection} WHERE id = ?",
        [changes[field] for field in columns] + [record_id],
    ))


def _delete(table: str, record_id: int) -> bool:
    """Delete one row from a module-selected table; foreign keys protect dependents."""
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute(f"DELETE FROM dbo.{table} OUTPUT DELETED.id WHERE id = ?", record_id)
        return cursor.fetchone() is not None


_COURSE_FIELDS = ("course_code", "title", "description", "credits", "department_id", "status")
_COURSE_SELECT = "SELECT id, course_code, title, description, credits, department_id, status FROM dbo.Courses"


def get_all_courses(
    q: str | None = None, department_id: int | None = None, lecturer_id: int | None = None,
) -> list[dict]:
    """Search catalog entries by literal text, department, and lecturer participation."""
    conditions = []
    params = []
    if q:
        # SQL Server treats %, _, and [ as pattern characters in LIKE.
        escaped = q.replace("~", "~~").replace("%", "~%").replace("_", "~_").replace("[", "~[")
        pattern = f"%{escaped}%"
        conditions.append("(course_code LIKE ? ESCAPE '~' OR title LIKE ? ESCAPE '~')")
        params.extend((pattern, pattern))
    if department_id is not None:
        conditions.append("department_id = ?")
        params.append(department_id)
    if lecturer_id is not None:
        conditions.append("""EXISTS (
            SELECT 1 FROM dbo.LecturersCourseParticipations AS p
            WHERE p.course_id = dbo.Courses.id AND p.lecturer_id = ?
        )""")
        params.append(lecturer_id)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return _fetch_all(_COURSE_SELECT + where + " ORDER BY id", *params)


def get_course_by_id(course_id: int) -> dict | None:
    """Find a catalog record by its primary key."""
    return _fetch_one(_COURSE_SELECT + " WHERE id = ?", course_id)


def get_course_by_code(course_code: str) -> dict | None:
    """Look up a course by its case-insensitive catalog code."""
    return _fetch_one(_COURSE_SELECT + " WHERE UPPER(course_code) = UPPER(?)", course_code)


def get_courses_by_department(department_name: str) -> list[dict]:
    """List courses offered by the named department."""
    return _fetch_all("""
        SELECT c.id, c.course_code, c.title, c.description, c.credits, d.name AS department_name, c.status
        FROM dbo.Courses AS c
        JOIN dbo.Departments AS d ON d.id = c.department_id
        WHERE UPPER(d.name) = UPPER(?) ORDER BY c.id
    """, department_name)


def get_courses_by_status(status: str) -> list[dict]:
    """List catalog records with the given status."""
    return _fetch_all(_COURSE_SELECT + " WHERE UPPER(status) = UPPER(?) ORDER BY id", status)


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
        return _row(cursor)


def update_course(course_id: int, changes: dict) -> dict | None:
    """Patch catalog fields, including an explicitly cleared description."""
    with transaction() as connection:
        return _update(connection.cursor(), "Courses", _COURSE_FIELDS, course_id, changes)


def delete_course(course_id: int) -> bool:
    """Delete a catalog entry if it has no dependent records."""
    return _delete("Courses", course_id)


def get_all_terms() -> list[dict]:
    """List academic terms in stable ID order."""
    return _fetch_all("SELECT id, academic_year, semester FROM dbo.Terms ORDER BY id")


def get_term_by_id(term_id: int) -> dict | None:
    """Find the academic year and semester for a term ID."""
    return _fetch_one("SELECT id, academic_year, semester FROM dbo.Terms WHERE id = ?", term_id)


def create_term(term_data: dict) -> dict:
    """Insert an academic year and semester and return the stored term."""
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Terms (academic_year, semester)
            OUTPUT INSERTED.id, INSERTED.academic_year, INSERTED.semester VALUES (?, ?)
        """, term_data["academic_year"], term_data["semester"])
        return _row(cursor)


def update_term(term_id: int, changes: dict) -> dict | None:
    """Update the supplied year or semester for an existing term."""
    with transaction() as connection:
        return _update(connection.cursor(), "Terms", ("academic_year", "semester"), term_id, changes)


def delete_term(term_id: int) -> bool:
    """Delete a term if no offering refers to it."""
    return _delete("Terms", term_id)


_OFFERING_SELECT = "SELECT id, course_id, term_id, status FROM dbo.CourseOfferings"


def get_all_course_offerings() -> list[dict]:
    """List offerings across all terms."""
    return _fetch_all(_OFFERING_SELECT + " ORDER BY id")


def get_offerings_by_term(term_id: int, course_id: int | None = None) -> list[dict]:
    """List offerings with their class counts, including offerings with zero classes."""
    course_filter = "AND o.course_id = ?" if course_id is not None else ""
    params = (term_id, course_id) if course_id is not None else (term_id,)
    return _fetch_all(f"""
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
    """Find a course offering by primary key."""
    return _fetch_one(_OFFERING_SELECT + " WHERE id = ?", offering_id)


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
        return _row(cursor)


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
        return _update(cursor, "CourseOfferings", ("course_id", "term_id", "status"), offering_id, changes)


def delete_course_offering(offering_id: int) -> bool:
    """Delete an offering if it has no classes or student requests."""
    return _delete("CourseOfferings", offering_id)


_CLASS_SELECT = """
    SELECT cl.id, cl.offering_id, cl.class_code, cl.lecturer_id, u.full_name AS lecturer_name,
           cl.room, cl.day_of_week, cl.start_time, cl.end_time, cl.capacity, cl.status
    FROM dbo.CourseClasses AS cl
    LEFT JOIN dbo.Users AS u ON u.id = cl.lecturer_id
"""
_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def get_classes_by_offering_id(offering_id: int) -> list[dict]:
    """Read an offering's class schedule and lecturer names, ordered by weekday and time."""
    return _fetch_all(_CLASS_SELECT + """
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
    record = _fetch_one(_CLASS_SELECT + " WHERE cl.id = ?", class_id)
    return _class_detail(record) if record else None


def _lecturer_by_name(cursor, name: str):
    """Resolve a lecturer by name, rejecting names shared by several accounts."""
    rows = cursor.execute("""
        SELECT TOP (2) id, status FROM dbo.Users WITH (HOLDLOCK)
        WHERE UPPER(role) = 'LECTURER' AND UPPER(full_name) = UPPER(?) ORDER BY id
    """, name).fetchall()
    if len(rows) > 1:
        raise ValueError("Lecturer name matches multiple accounts")
    return rows[0] if rows else None


def _active_lecturer_id(cursor, name: str) -> int:
    """Require an identifiable, active lecturer for a write command."""
    lecturer = _lecturer_by_name(cursor, name)
    if lecturer is None:
        raise ValueError("Lecturer not found")
    if lecturer.status.casefold() != "active":
        raise ValueError("Lecturer is inactive")
    return lecturer.id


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
        values["lecturer_id"] = _active_lecturer_id(cursor, values.pop("lecturer"))
    if "day_of_week" in values:
        values["day_of_week"] = _WEEKDAYS.index(values["day_of_week"]) + 1
    if "status" in values:
        values["status"] = {"Active": "Open", "Inactive": "Closed"}[values["status"]]
    return values


def _read_class_detail(cursor, class_id: int) -> dict:
    """Read back a class and its assigned lecturer on the command's connection."""
    return _class_detail(_row(cursor.execute(_CLASS_SELECT + " WHERE cl.id = ?", class_id)))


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
        _update(cursor, "CourseClasses", _CLASS_FIELDS, class_id, values)
        return _read_class_detail(cursor, class_id)


def delete_course_class(class_id: int) -> bool:
    """Delete a class if no student request references it."""
    return _delete("CourseClasses", class_id)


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
    record = _fetch_one(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id)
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
        lecturer_id = _active_lecturer_id(cursor, participation_data["lecturer"])
        course_ids = _course_ids(cursor, participation_data)
        first_id = None
        for course_id in course_ids:
            pair_id = cursor.execute("""
                INSERT INTO dbo.LecturersCourseParticipations (lecturer_id, course_id)
                OUTPUT INSERTED.id VALUES (?, ?)
            """, lecturer_id, course_id).fetchval()
            if first_id is None:
                first_id = pair_id
        first = _row(cursor.execute(_PARTICIPATION_SELECT + " WHERE p.id = ?", first_id))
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
        lecturer_id = _active_lecturer_id(cursor, changes["lecturer"])
        course_id = _course_ids(cursor, changes)[0]
        if (lecturer_id, course_id) != (current.lecturer_id, current.course_id):
            _check_participation_unused(cursor, current.lecturer_id, current.course_id)
            cursor.execute("""
                UPDATE dbo.LecturersCourseParticipations SET lecturer_id = ?, course_id = ? WHERE id = ?
            """, lecturer_id, course_id, participation_id)
        record = _row(cursor.execute(_PARTICIPATION_SELECT + " WHERE p.id = ?", participation_id))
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


def get_course_by_lecturer(lecturer_name: str) -> list[dict]:
    """List all participation courses for one named lecturer, including inactive accounts."""
    with closing(get_connection()) as connection:
        cursor = connection.cursor()
        lecturer = _lecturer_by_name(cursor, lecturer_name)
        if lecturer is None:
            return []
        return _rows(cursor.execute("""
            SELECT c.id, c.course_code, c.title, c.credits, d.name AS department_name, c.status
            FROM dbo.LecturersCourseParticipations AS p
            JOIN dbo.Courses AS c ON c.id = p.course_id
            JOIN dbo.Departments AS d ON d.id = c.department_id
            WHERE p.lecturer_id = ?
            ORDER BY c.id
        """, lecturer.id))
