"""SQL Server queries for registration confirmation."""

from app.modules.registration.repository import CLASS_OUTPUT
from app.shared.database.rows import fetch_one_dict


def lock_course_requests_by_term(cursor, student_id, term_id):
    """Lock every Selected course request of the student in the term, or raise without changes.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        student_id: Student primary key.
        term_id: Term primary key.

    Returns:
        Locked request IDs in ascending order, empty when nothing was Selected.
    """
    cursor.execute("EXEC dbo.sp_LockCourseRequestsByTerm @student_id = ?, @term_id = ?", student_id, term_id)
    return [row[0] for row in cursor.fetchall()]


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
        SET NOCOUNT ON;
        DECLARE @changed TABLE (id INT PRIMARY KEY);
        INSERT INTO dbo.StudentEnrollments
            (course_request_id, class_request_id, status, progress_score, final_score, letter_grade)
        OUTPUT INSERTED.id INTO @changed
        VALUES (?, ?, 'Verified', NULL, NULL, NULL);
        SELECT e.id, e.course_request_id, e.class_request_id, e.status,
               e.progress_score, e.final_score, e.letter_grade
        FROM dbo.StudentEnrollments e JOIN @changed x ON x.id = e.id;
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
