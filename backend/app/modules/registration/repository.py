"""Parameterized SQL Server queries. The caller owns the transaction and cursor."""


def _one(cursor):
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(zip((column[0] for column in cursor.description), row))


def _all(cursor):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_account(cursor, user_id):
    cursor.execute("""
        SELECT id, role, status
        FROM dbo.Users WITH (HOLDLOCK)
        WHERE id = ?
    """, user_id)
    return _one(cursor)


def get_student_profile(cursor, student_id, *, write=False):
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
    return _one(cursor)


def get_offering(cursor, offering_id):
    cursor.execute("""
        SELECT o.id, o.term_id, o.status AS offering_status, c.status AS course_status
        FROM dbo.CourseOfferings o WITH (HOLDLOCK)
        JOIN dbo.Courses c WITH (HOLDLOCK) ON c.id = o.course_id
        WHERE o.id = ?
    """, offering_id)
    return _one(cursor)


def course_request_exists(cursor, student_id, offering_id):
    cursor.execute("""
        SELECT id FROM dbo.StudentCourseRequests
        WHERE student_id = ? AND offering_id = ?
    """, student_id, offering_id)
    return cursor.fetchone() is not None


def insert_course_request(cursor, student_id, offering_id):
    cursor.execute("""
        INSERT INTO dbo.StudentCourseRequests (student_id, offering_id, status, selected_at)
        OUTPUT INSERTED.id, INSERTED.student_id, INSERTED.offering_id, INSERTED.status,
               INSERTED.selected_at, INSERTED.locked_at
        VALUES (?, ?, 'Selected', SYSUTCDATETIME())
    """, student_id, offering_id)
    return _one(cursor)


def get_owned_course_request(cursor, student_id, request_id):
    cursor.execute("""
        SELECT id, student_id, offering_id, status, selected_at, locked_at
        FROM dbo.StudentCourseRequests WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ? AND student_id = ?
    """, request_id, student_id)
    return _one(cursor)


def course_request_has_dependents(cursor, request_id):
    cursor.execute("""
        SELECT CASE WHEN EXISTS (
            SELECT 1 FROM dbo.StudentClassRequests WHERE course_request_id = ?
        ) OR EXISTS (
            SELECT 1 FROM dbo.StudentEnrollments WHERE course_request_id = ?
        ) THEN 1 ELSE 0 END
    """, request_id, request_id)
    return bool(cursor.fetchone()[0])


def delete_course_request(cursor, request_id):
    cursor.execute("""
        DELETE FROM dbo.StudentCourseRequests
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return cursor.rowcount == 1


def term_exists(cursor, term_id):
    cursor.execute("SELECT id FROM dbo.Terms WITH (HOLDLOCK) WHERE id = ?", term_id)
    return cursor.fetchone() is not None


_TERM_SELECTION = """
    WHERE cr.student_id = ? AND o.term_id = ? AND cr.status = 'Selected'
"""


def get_selected_course_requests(cursor, student_id, term_id):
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
    return _all(cursor)


def lock_selected_course_requests(cursor, student_id, term_id):
    cursor.execute("""
        UPDATE cr SET status = 'Locked', locked_at = SYSUTCDATETIME()
        OUTPUT INSERTED.id
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
    """ + _TERM_SELECTION, student_id, term_id)
    return sorted(row[0] for row in cursor.fetchall())


def get_course_request_for_class(cursor, student_id, class_request_id):
    cursor.execute("""
        SELECT cr.id, cr.student_id, cr.offering_id, cr.status
        FROM dbo.StudentCourseRequests cr WITH (UPDLOCK, HOLDLOCK)
        JOIN dbo.StudentClassRequests xr ON xr.course_request_id = cr.id
        WHERE xr.id = ? AND cr.student_id = ?
    """, class_request_id, student_id)
    return _one(cursor)


def get_class_request(cursor, course_request_id, class_request_id=None):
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
    return _one(cursor)


def get_class(cursor, class_id):
    # Hold the same class row through the occupancy read and any enrollment write.
    cursor.execute("""
        SELECT id, offering_id, status, capacity
        FROM dbo.CourseClasses WITH (UPDLOCK, HOLDLOCK)
        WHERE id = ?
    """, class_id)
    return _one(cursor)


def get_enrollments_for_requests(cursor, course_request_id, class_request_id):
    # Either FK can identify a stray enrollment. Equality on both would hide it.
    cursor.execute("""
        SELECT TOP (2) id, course_request_id, class_request_id, status,
                       progress_score, final_score, letter_grade
        FROM dbo.StudentEnrollments
        WHERE course_request_id = ? OR class_request_id = ?
        ORDER BY id
    """, course_request_id, class_request_id)
    return _all(cursor)


def count_class_enrollments(cursor, class_id):
    cursor.execute("""
        SELECT COUNT(CASE WHEN e.status IN ('Verified', 'Studying', 'Completed') THEN 1 END),
               COUNT(CASE WHEN e.status = 'Dropped' THEN 1 END)
        FROM dbo.StudentEnrollments e
        JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
        WHERE xr.class_id = ?
    """, class_id)
    occupied, dropped = cursor.fetchone()
    return occupied, dropped


_CLASS_OUTPUT = """
    OUTPUT INSERTED.id, INSERTED.course_request_id, INSERTED.class_id, INSERTED.status,
           INSERTED.selected_at, INSERTED.locked_at
"""


def insert_class_request(cursor, course_request_id, student_id, class_id):
    cursor.execute("""
        INSERT INTO dbo.StudentClassRequests
            (course_request_id, student_id, class_id, status, selected_at)
    """ + _CLASS_OUTPUT + """
        VALUES (?, ?, ?, 'Selected', SYSUTCDATETIME())
    """, course_request_id, student_id, class_id)
    return _one(cursor)


def replace_class_request(cursor, request_id, class_id):
    cursor.execute("""
        UPDATE dbo.StudentClassRequests SET class_id = ?, selected_at = SYSUTCDATETIME()
    """ + _CLASS_OUTPUT + """
        WHERE id = ? AND status = 'Selected'
    """, class_id, request_id)
    return _one(cursor)


def delete_class_request(cursor, request_id):
    cursor.execute("""
        DELETE FROM dbo.StudentClassRequests
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return cursor.rowcount == 1


def lock_class_request(cursor, request_id):
    cursor.execute("""
        UPDATE dbo.StudentClassRequests SET status = 'Locked', locked_at = SYSUTCDATETIME()
    """ + _CLASS_OUTPUT + """
        WHERE id = ? AND status = 'Selected'
    """, request_id)
    return _one(cursor)


def insert_enrollment(cursor, course_request_id, class_request_id):
    cursor.execute("""
        INSERT INTO dbo.StudentEnrollments
            (course_request_id, class_request_id, status, progress_score, final_score, letter_grade)
        OUTPUT INSERTED.id, INSERTED.course_request_id, INSERTED.class_request_id, INSERTED.status,
               INSERTED.progress_score, INSERTED.final_score, INSERTED.letter_grade
        VALUES (?, ?, 'Verified', NULL, NULL, NULL)
    """, course_request_id, class_request_id)
    return _one(cursor)


def list_requests(cursor, student_id, filters, *, classes=False):
    source = """
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
    """
    page_id = "cr.id"
    class_request_id = "children.first_id"
    if classes:
        source += " JOIN dbo.StudentClassRequests x ON x.course_request_id = cr.id"
        page_id = "x.id"
        class_request_id = "p.page_id"

    source += " WHERE cr.student_id = ?"
    params = [student_id]
    if filters.term_id is not None:
        source += " AND o.term_id = ?"
        params.append(filters.term_id)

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
            ORDER BY {page_id} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        )
        SELECT p.course_request_id, p.student_id, p.offering_id, p.course_request_status,
               p.course_selected_at, p.course_locked_at, p.term_id, c.course_code, c.title,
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
        CROSS APPLY (
            SELECT MIN(child.id) AS first_id, COUNT(*) AS class_request_count
            FROM dbo.StudentClassRequests child
            WHERE child.course_request_id = p.course_request_id
        ) children
        LEFT JOIN dbo.StudentClassRequests xr ON xr.id = {class_request_id}
        LEFT JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
        LEFT JOIN dbo.StudentEnrollments e
            ON e.course_request_id = p.course_request_id AND e.class_request_id = xr.id
        ORDER BY p.page_id
    """, *params, filters.offset, filters.limit)
    return {"items": _all(cursor), "total": total, "limit": filters.limit, "offset": filters.offset}
