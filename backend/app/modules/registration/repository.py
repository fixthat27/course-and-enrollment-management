"""SQL Server queries for registration."""

from app.modules.courses.utils import literal_pattern
from app.shared.database.rows import fetch_all_dicts, fetch_one_dict


def get_account(cursor, user_id):
    """Read role and status while holding the account row through registration.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user_id: User primary key.

    Returns:
        The account row, or None.
    """
    cursor.execute("""
        SELECT id, role, status
        FROM dbo.Users WITH (HOLDLOCK)
        WHERE id = ?
    """, user_id)
    return fetch_one_dict(cursor)


def get_student_profile(cursor, student_id, *, write=False):
    """Read student code and detect competing role profiles under a shared or exclusive lock.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        write: Use XLOCK for a writer and HOLDLOCK for a reader.

    Returns:
        The profile and conflicting_profile flag, or None.
    """
    # Keep the page stable for readers and serialize writes for the same student.
    lock = "XLOCK, HOLDLOCK" if write else "HOLDLOCK"
    cursor.execute(f"""
        SELECT id, student_code,
            CASE WHEN EXISTS (SELECT 1 FROM dbo.Managers m WHERE m.id = s.id)
                 OR EXISTS (SELECT 1 FROM dbo.Lecturers l WHERE l.id = s.id)
                 THEN 1 ELSE 0 END AS conflicting_profile
        FROM dbo.Students s WITH ({lock})
        WHERE s.id = ?
    """, student_id)
    return fetch_one_dict(cursor)


def get_offering(cursor, offering_id):
    """Join the requested offering to its course and hold both status reads.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        offering_id: Offering primary key.

    Returns:
        The offering ID, term, credits and both statuses, or None.
    """
    cursor.execute("""
        SELECT o.id, o.term_id, o.status AS offering_status, c.status AS course_status, c.credits
        FROM dbo.CourseOfferings o WITH (HOLDLOCK)
        JOIN dbo.Courses c WITH (HOLDLOCK) ON c.id = o.course_id
        WHERE o.id = ?
    """, offering_id)
    return fetch_one_dict(cursor)


def get_owned_course_request(cursor, student_id, request_id):
    """Lock a course request only if it belongs to the given student.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        request_id: Primary key of the request being read or changed.

    Returns:
        The request including selection and lock times, or None.
    """
    cursor.execute("""
        SELECT id, student_id, offering_id, status, selected_at, locked_at
        FROM dbo.StudentCourseRequests WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ? AND student_id = ?
    """, request_id, student_id)
    return fetch_one_dict(cursor)


def get_course_request_for_class(cursor, student_id, class_request_id):
    """Lock the parent course request of a class selection owned by the student.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        class_request_id: Class request primary key.

    Returns:
        The parent ID, student, offering and status, or None.
    """
    cursor.execute("""
        SELECT cr.id, cr.student_id, cr.offering_id, cr.status
        FROM dbo.StudentCourseRequests cr WITH (UPDLOCK, HOLDLOCK)
        JOIN dbo.StudentClassRequests xr ON xr.course_request_id = cr.id
        WHERE xr.id = ? AND cr.student_id = ?
    """, class_request_id, student_id)
    return fetch_one_dict(cursor)


def get_class_request(cursor, course_request_id, class_request_id=None):
    """Read the first child by ID and flag siblings, locking a specified child for update.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_request_id: Course request primary key.
        class_request_id: Optional child ID to lock and match alongside its parent.

    Returns:
        The child with timestamps and sibling flag, or None.
    """
    where = "xr.course_request_id = ?"
    params = [course_request_id]
    lock = ""
    if class_request_id is not None:
        # Lock a known row by ID. The parent lock already protects creation.
        lock = " WITH (UPDLOCK, HOLDLOCK)"
        where += " AND xr.id = ?"
        params.append(class_request_id)
    cursor.execute(f"""
        SELECT TOP (1) xr.id, xr.course_request_id, xr.student_id, xr.class_id, xr.status,
               xr.selected_at, xr.locked_at,
               CASE WHEN EXISTS (
                   SELECT 1 FROM dbo.StudentClassRequests sibling
                   WHERE sibling.course_request_id = xr.course_request_id AND sibling.id <> xr.id
               ) THEN 1 ELSE 0 END AS has_sibling
        FROM dbo.StudentClassRequests xr{lock}
        WHERE {where}
        ORDER BY xr.id
    """, *params)
    return fetch_one_dict(cursor)


def get_class(cursor, class_id):
    """Lock a class row with UPDLOCK and HOLDLOCK before checking occupancy.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        The class ID, offering, capacity, status and schedule, or None.
    """
    # Hold the same class row through the occupancy read and any enrollment write.
    cursor.execute("""
        SELECT id, offering_id, status, capacity, day_of_week, start_time, end_time
        FROM dbo.CourseClasses WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ?
    """, class_id)
    return fetch_one_dict(cursor)


def get_enrollments_for_requests(cursor, course_request_id, class_request_id):
    """Read up to two enrollments matching either request key to detect inconsistent links.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_request_id: Course request primary key.
        class_request_id: Class request primary key.

    Returns:
        Enrollment dictionaries in ascending ID order.
    """
    # Either FK can identify a stray enrollment. Equality on both would hide it.
    cursor.execute("""
        SELECT TOP (2) id, course_request_id, class_request_id, status,
                       progress_score, final_score, letter_grade
        FROM dbo.StudentEnrollments
        WHERE course_request_id = ? OR class_request_id = ?
        ORDER BY id
    """, course_request_id, class_request_id)
    return fetch_all_dicts(cursor)


def count_class_enrollments(cursor, class_id):
    """Count the class's enrollments of every status, because Dropped and Completed keep their seats.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        class_id: Class primary key.

    Returns:
        The number of occupied seats in this class.
    """
    cursor.execute("""
        SELECT COUNT(e.id)
        FROM dbo.StudentEnrollments e
        JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
        WHERE xr.class_id = ?
    """, class_id)
    return cursor.fetchone()[0]


CLASS_OUTPUT = """
    OUTPUT INSERTED.id, INSERTED.course_request_id, INSERTED.class_id, INSERTED.status,
           INSERTED.selected_at, INSERTED.locked_at
"""


def student_term_credits(cursor, student_id, term_id):
    """Sum the credits of all Selected and Locked course requests in one term.

    Args:
        cursor: Open ODBC cursor whose transaction already holds the student row lock.
        student_id: Student primary key.
        term_id: Term primary key.

    Returns:
        Total credits, or 0 without requests.
    """
    return cursor.execute("SELECT dbo.fn_StudentTermCredits(?, ?)", student_id, term_id).fetchval()


def inconsistent_enrollment_link(cursor, student_id):
    """Find a broken link between the student's requests, classes and official enrollments.

    An enrollment is reached through either request key, so a swapped link is found for both students.

    Args:
        cursor: Open ODBC cursor whose transaction already holds the student row lock.
        student_id: Student primary key.

    Returns:
        The course request ID of one inconsistent record, or None.
    """
    return cursor.execute("""
        DECLARE @student INT = ?;
        WITH owned AS (
            SELECT e.id FROM dbo.StudentEnrollments e
            JOIN dbo.StudentCourseRequests cr ON cr.id = e.course_request_id WHERE cr.student_id = @student
            UNION
            SELECT e.id FROM dbo.StudentEnrollments e
            JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
            JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
            WHERE @student IN (xr.student_id, cr.student_id)
        ), issues AS (
            SELECT e.course_request_id
            FROM owned
            JOIN dbo.StudentEnrollments e ON e.id = owned.id
            JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
            JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
            JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
            WHERE e.course_request_id <> xr.course_request_id OR xr.student_id <> cr.student_id
               OR cl.offering_id <> cr.offering_id OR xr.status <> 'Locked' OR cr.status <> 'Locked'
            UNION ALL
            SELECT xr.course_request_id
            FROM dbo.StudentClassRequests xr
            JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
            WHERE cr.student_id = @student AND (
                (xr.status = 'Locked' AND NOT EXISTS (
                    SELECT 1 FROM dbo.StudentEnrollments e WHERE e.class_request_id = xr.id))
                OR EXISTS (SELECT 1 FROM dbo.StudentClassRequests sibling
                           WHERE sibling.course_request_id = xr.course_request_id AND sibling.id <> xr.id))
        )
        SELECT MIN(course_request_id) FROM issues
    """, student_id).fetchval()


def list_requests(cursor, student_id, filters, *, classes=False):
    """Count matching requests, page their IDs, then join registration progress without multiplying the page.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        filters: Validated term, literal course search and pagination parameters.
        classes: Page class request IDs when true, course request IDs otherwise.

    Returns:
        Items in the requested order with total, limit and offset.
    """
    source = """
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
        JOIN dbo.Courses c ON c.id = o.course_id
        JOIN dbo.Terms t ON t.id = o.term_id
        JOIN dbo.Departments d ON d.id = c.department_id
    """
    order = {"department": "d.name, c.course_code", "name": "c.title", "code": "c.course_code"}[filters.sort]
    page_id = "cr.id"
    class_request_id = "children.first_id"
    if classes:
        source += " JOIN dbo.StudentClassRequests x ON x.course_request_id = cr.id"
        source += " JOIN dbo.CourseClasses target ON target.id = x.class_id"
        page_id = "x.id"
        class_request_id = "p.page_id"

    source += " WHERE cr.student_id = ?"
    params = [student_id]
    if filters.term_id is not None:
        source += " AND o.term_id = ?"
        params.append(filters.term_id)
    if filters.q:
        fields = ["c.course_code", "c.title"]
        if classes:
            fields.append("target.class_code")
        source += " AND (" + " OR ".join(f"LOWER({field}) LIKE LOWER(?)" for field in fields) + ")"
        params += [literal_pattern(filters.q)] * len(fields)
    if filters.term:
        source += " AND CONVERT(VARCHAR(12), t.academic_year * 10 + t.semester) LIKE ?"
        params.append(literal_pattern(filters.term))

    cursor.execute("SELECT COUNT(*) " + source, *params)
    total = cursor.fetchone()[0]
    # Page request IDs first. Each enrollment pair is unique in the DDL.
    cursor.execute(f"""
        WITH page AS (
            SELECT {page_id} AS page_id, cr.id AS course_request_id, cr.student_id, cr.offering_id,
                   cr.status AS course_request_status, cr.selected_at AS course_selected_at,
                   cr.locked_at AS course_locked_at,
                   o.term_id, o.course_id
            {source}
            ORDER BY {order}, {page_id} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        )
        SELECT p.course_request_id, p.student_id, p.offering_id, p.course_request_status,
               p.course_selected_at, p.course_locked_at, p.term_id, c.course_code, c.title, c.credits,
               xr.id AS class_request_id, xr.class_id, xr.student_id AS class_student_id,
               xr.status AS class_request_status, xr.selected_at, xr.locked_at, cl.class_code,
               cl.offering_id AS class_offering_id, children.class_request_count,
               e.id AS enrollment_id, e.status AS enrollment_status,
               CASE WHEN EXISTS (
                   SELECT 1 FROM dbo.StudentEnrollments other
                   WHERE (other.course_request_id = p.course_request_id OR other.class_request_id = xr.id)
                     AND (e.id IS NULL OR other.id <> e.id)
               ) THEN 1 ELSE 0 END AS conflicting_enrollment
        FROM page p
        JOIN dbo.Courses c ON c.id = p.course_id
        JOIN dbo.Departments d ON d.id = c.department_id
        CROSS APPLY (
            SELECT MIN(child.id) AS first_id, COUNT(*) AS class_request_count
            FROM dbo.StudentClassRequests child
            WHERE child.course_request_id = p.course_request_id
        ) children
        LEFT JOIN dbo.StudentClassRequests xr ON xr.id = {class_request_id}
        LEFT JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
        LEFT JOIN dbo.StudentEnrollments e
            ON e.course_request_id = p.course_request_id AND e.class_request_id = xr.id
        ORDER BY {order}, p.page_id
    """, *params, filters.offset, filters.limit)
    return {"items": fetch_all_dicts(cursor), "total": total, "limit": filters.limit, "offset": filters.offset}


def has_schedule_conflict(cursor, student_id, term_id, target, exclude_id, include_drafts):
    """Check BR-17 while the caller holds the student's write lock and target class lock."""
    cursor.execute("""
        SELECT TOP (1) cl.id
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.StudentClassRequests xr ON xr.course_request_id = cr.id
        LEFT JOIN dbo.StudentEnrollments e ON e.class_request_id = xr.id AND e.course_request_id = cr.id
        JOIN dbo.CourseClasses cl WITH (HOLDLOCK)
            ON cl.id = xr.class_id AND cl.offering_id = cr.offering_id
        JOIN dbo.CourseOfferings o WITH (HOLDLOCK) ON o.id = cl.offering_id
        WHERE cr.student_id = ? AND o.term_id = ?
          AND xr.id <> ? AND (e.status IN ('Verified', 'Studying', 'Completed')
              OR (? = 1 AND xr.status = 'Selected'))
          AND cl.day_of_week = ?
          AND cl.start_time < ? AND ? < cl.end_time
    """, student_id, term_id, exclude_id, int(include_drafts), target["day_of_week"], target["end_time"], target["start_time"])
    return cursor.fetchone() is not None


def window_open(cursor, term_id, phase):
    """Hold the term through the write. Both bounds use the database clock."""
    return cursor.execute("""
        SELECT 1 FROM dbo.Terms WITH (HOLDLOCK)
        WHERE id=? AND is_current=1 AND (
            (?='course' AND course_reg_start<=SYSUTCDATETIME() AND SYSUTCDATETIME()<course_reg_end)
            OR (?='class' AND class_reg_start<=SYSUTCDATETIME() AND SYSUTCDATETIME()<class_reg_end))
    """, term_id, phase, phase).fetchone() is not None
