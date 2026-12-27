"""Parameterized lecturer reads and writes on a service-owned transaction."""

from app.modules.courses.utils import literal_pattern
from app.shared.database.rows import fetch_all_dicts, fetch_one_dict


def _page(cursor, columns, source, params, order, page):
    """Count before paging, even when the offset exceeds the result size.

    Args:
        cursor: Transaction cursor.
        columns: Internal projection.
        source: Internal FROM and WHERE clauses.
        params: Bound filter values.
        order: Allowlisted stable ordering.
        page: Limit and offset.

    Returns:
        Rows and total matching the same predicates.
    """
    limit, offset = page
    total = cursor.execute("SELECT COUNT(*) " + source, *params).fetchval()
    cursor.execute(
        f"SELECT {columns} {source} ORDER BY {order} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
        *params, offset, limit,
    )
    return dict(items=fetch_all_dicts(cursor), total=total, limit=limit, offset=offset)


def assignments(cursor, lecturer, filters):
    """Find assigned classes, including empty ones, ordered by portal choice then ID.

    Args:
        cursor: Transaction cursor.
        lecturer: Authenticated lecturer ID.
        filters: Current flag, optional term and literal search, sort and page.

    Returns:
        Assignment page.
    """
    source = """
        FROM dbo.fn_GetLecturerClasses(?) a
        JOIN dbo.vw_ClassOccupancy v ON v.class_id = a.id
        WHERE a.is_current = ?
    """
    params = [lecturer, filters.is_current]
    if filters.term_id is not None:
        source += " AND a.term_id = ?"
        params.append(filters.term_id)
    if filters.q:
        source += """ AND (LOWER(a.class_code) LIKE LOWER(?) OR LOWER(a.course_code) LIKE LOWER(?)
            OR LOWER(a.title) LIKE LOWER(?) OR CONVERT(varchar(12), a.academic_year*10+a.semester) LIKE ?)"""
        params.extend([literal_pattern(filters.q)] * 4)
    order = {"department": "a.department_name, a.course_code", "name": "a.title", "code": "a.class_code"}
    return _page(cursor, "a.*, v.enrolled_count", source, params, order[filters.sort] + ", a.id",
                 (filters.limit, filters.offset))


def class_owner(cursor, class_id):
    """Hold the class assignment through both roster queries.

    Args:
        cursor: Transaction cursor.
        class_id: Requested class.

    Returns:
        Lecturer ID row or None.
    """
    cursor.execute("SELECT lecturer_id FROM dbo.CourseClasses WITH (HOLDLOCK) WHERE id=?", class_id)
    return fetch_one_dict(cursor)


_LINKS = """
    JOIN dbo.StudentClassRequests x ON x.id=e.class_request_id AND x.status='Locked'
    JOIN dbo.StudentCourseRequests r ON r.id=x.course_request_id AND r.id=e.course_request_id
        AND r.student_id=x.student_id AND r.status='Locked'
    JOIN dbo.CourseClasses cl WITH (HOLDLOCK) ON cl.id=x.class_id AND cl.offering_id=r.offering_id
"""


def roster(cursor, class_id, page):
    """Read Q09 in student code order, excluding Dropped and drafts.

    Args:
        cursor: Transaction cursor holding the authorized class.
        class_id: Assigned class ID.
        page: Limit and offset.

    Returns:
        Roster page, possibly empty.
    """
    source = "FROM dbo.StudentEnrollments e " + _LINKS + """
        JOIN dbo.Students s ON s.id=r.student_id
        JOIN dbo.Users u ON u.id=s.id
        WHERE cl.id=? AND e.status IN ('Verified','Studying','Completed')
    """
    columns = """e.id AS enrollment_id, s.id AS student_id, s.student_code, u.full_name,
                 u.email, e.status, e.progress_score, e.final_score, e.letter_grade"""
    return _page(cursor, columns, source, [class_id], "s.student_code, e.id", page)


def lock_enrollment(cursor, enrollment_id):
    """Read the assignment while serializing writes to the enrollment.

    Args:
        cursor: Transaction cursor held through the write.
        enrollment_id: Target enrollment.

    Returns:
        Enrollment with lecturer ID or None for absent or inconsistent links.
    """
    cursor.execute("""
        SELECT e.id, e.class_request_id, e.status, e.progress_score, e.final_score,
               e.letter_grade, cl.lecturer_id
        FROM dbo.StudentEnrollments e WITH (UPDLOCK, HOLDLOCK)
    """ + _LINKS + " WHERE e.id=?", enrollment_id)
    return fetch_one_dict(cursor)


def update(cursor, enrollment_id, changes):
    """Read back the row after the grade trigger finishes.

    Args:
        cursor: Transaction cursor holding the authorized enrollment.
        enrollment_id: Locked enrollment ID.
        changes: Supplied score components or completion status.

    Returns:
        Updated enrollment.
    """
    keys = [key for key in ("progress_score", "final_score", "status") if key in changes]
    setters = ", ".join(f"{key}=?" for key in keys)
    cursor.execute(f"""
        SET NOCOUNT ON;
        DECLARE @changed TABLE (id INT PRIMARY KEY);
        UPDATE dbo.StudentEnrollments SET {setters}
        OUTPUT INSERTED.id INTO @changed WHERE id=?;
        SELECT e.id, e.class_request_id, e.status, e.progress_score, e.final_score, e.letter_grade
        FROM dbo.StudentEnrollments e JOIN @changed x ON x.id=e.id;
    """, *(changes[key] for key in keys), enrollment_id)
    return fetch_one_dict(cursor)
