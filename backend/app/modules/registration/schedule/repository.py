"""SQL Server queries for the student timetable."""

from app.shared.repository import fetch_page


def schedule_page(student_id, term_id, limit, offset):
    """Q08. Read confirmed classes of one student and term, excluding drafts and Dropped.

    Args:
        student_id: Student primary key.
        term_id: Term primary key.
        limit: Maximum rows.
        offset: Rows to skip.

    Returns:
        Page envelope ordered by weekday, start time and class ID.
    """
    return fetch_page("""
        SELECT e.id, e.id AS enrollment_id, cl.id AS class_id, cl.class_code, c.course_code, c.title,
               cl.room, cl.day_of_week, cl.start_time, cl.end_time, u.full_name AS lecturer_name
        FROM dbo.StudentEnrollments e
        JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
        JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
        JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
        JOIN dbo.CourseOfferings o ON o.id = cl.offering_id
        JOIN dbo.Courses c ON c.id = o.course_id
        JOIN dbo.Users u ON u.id = cl.lecturer_id
        WHERE cr.student_id = ? AND o.term_id = ?
          AND e.status IN ('Verified', 'Studying', 'Completed')
    """, limit, offset, student_id, term_id, sort="schedule")
