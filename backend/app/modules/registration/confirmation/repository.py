"""SQL Server queries for registration confirmation."""

from app.modules.registration.repository import CLASS_OUTPUT
from app.shared.database.rows import fetch_all_dicts, fetch_one_dict


def term_exists(cursor, term_id):
    """Read a term ID under HOLDLOCK.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        term_id: Term primary key.

    Returns:
        True when the term exists.
    """
    cursor.execute("SELECT id FROM dbo.Terms WITH (HOLDLOCK) WHERE id = ?", term_id)
    return cursor.fetchone() is not None


_TERM_SELECTION = """
    WHERE cr.student_id = ? AND o.term_id = ? AND cr.status = 'Selected'
"""


def get_selected_course_requests(cursor, student_id, term_id):
    """Lock Selected requests for the student and term and read eligibility and dependent flags.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        term_id: Term primary key.

    Returns:
        Course request rows ordered by ascending request ID.
    """
    cursor.execute("""
        SELECT cr.id, cr.selected_at, cr.locked_at, o.status AS offering_status,
               c.status AS course_status,
               CASE WHEN EXISTS (
                   SELECT 1 FROM dbo.StudentClassRequests xr WHERE xr.course_request_id = cr.id
               ) OR EXISTS (
                   SELECT 1 FROM dbo.StudentEnrollments e WHERE e.course_request_id = cr.id
               ) THEN 1 ELSE 0 END AS has_dependents
        FROM dbo.StudentCourseRequests cr WITH (UPDLOCK, HOLDLOCK)
        JOIN dbo.CourseOfferings o WITH (HOLDLOCK) ON o.id = cr.offering_id
        JOIN dbo.Courses c WITH (HOLDLOCK) ON c.id = o.course_id
    """ + _TERM_SELECTION + " ORDER BY cr.id", student_id, term_id)
    return fetch_all_dicts(cursor)


def lock_selected_course_requests(cursor, student_id, term_id):
    """Set Locked and the UTC lock time on Selected requests for one student and term.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        term_id: Term primary key.

    Returns:
        Updated IDs sorted in ascending order.
    """
    cursor.execute("""
        UPDATE cr SET status = 'Locked', locked_at = SYSUTCDATETIME()
        OUTPUT INSERTED.id
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
    """ + _TERM_SELECTION, student_id, term_id)
    return sorted(row[0] for row in cursor.fetchall())


def lock_class_request(cursor, request_id):
    """Set Locked and the UTC lock time only on the specified Selected class request.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        request_id: Primary key of the request being read or changed.

    Returns:
        Updated class request columns, or None.
    """
    cursor.execute("""
        UPDATE dbo.StudentClassRequests SET status = 'Locked', locked_at = SYSUTCDATETIME()
    """ + CLASS_OUTPUT + """
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return fetch_one_dict(cursor)


def insert_enrollment(cursor, course_request_id, class_request_id):
    """Insert a Verified enrollment linking both requests with NULL initial grades.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        course_request_id: Course request primary key.
        class_request_id: Class request primary key.

    Returns:
        Inserted enrollment identifiers, status and grades.
    """
    cursor.execute("""
        INSERT INTO dbo.StudentEnrollments
            (course_request_id, class_request_id, status, progress_score, final_score, letter_grade)
        OUTPUT INSERTED.id, INSERTED.course_request_id, INSERTED.class_request_id, INSERTED.status,
               INSERTED.progress_score, INSERTED.final_score, INSERTED.letter_grade
        VALUES (?, ?, 'Verified', NULL, NULL, NULL)
    """, course_request_id, class_request_id)
    return fetch_one_dict(cursor)


def acquire_due_term(cursor):
    """One coordinator per DB, even with multiple ASGI workers. Hold term dates until done."""
    result = cursor.execute("""
        SET NOCOUNT ON;
        DECLARE @result int;
        EXEC @result=sys.sp_getapplock @Resource='RegistrationDeadlines',
            @LockMode='Exclusive', @LockOwner='Transaction', @LockTimeout=0;
        SELECT @result;
    """).fetchval()
    if result < 0:
        return None
    return cursor.execute("""
        SELECT id, IIF(course_reg_end<=SYSUTCDATETIME(),1,0) AS courses_due,
                   IIF(class_reg_end<=SYSUTCDATETIME(),1,0) AS classes_due
        FROM dbo.Terms WITH (HOLDLOCK) WHERE is_current=1
    """).fetchone()


def pending_students(cursor, term_id):
    return cursor.execute("""
        SELECT cr.student_id FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id=cr.offering_id
        WHERE o.term_id=? AND cr.status='Selected'
        GROUP BY cr.student_id ORDER BY cr.student_id
    """, term_id).fetchall()


def pending_classes(cursor, term_id):
    return cursor.execute("""
        SELECT cr.student_id, xr.id FROM dbo.StudentClassRequests xr
        JOIN dbo.StudentCourseRequests cr ON cr.id=xr.course_request_id
        JOIN dbo.CourseOfferings o ON o.id=cr.offering_id
        WHERE o.term_id=? AND cr.status='Locked' AND xr.status='Selected'
        ORDER BY xr.selected_at, xr.id
    """, term_id).fetchall()
