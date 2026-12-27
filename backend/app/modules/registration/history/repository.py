"""SQL Server queries for the student's academic history."""

from app.modules.courses.utils import literal_pattern
from app.shared.repository import fetch_page


def history_page(student_id, filters):
    """Q17. Read the student's enrollments in every term except the current one.

    Args:
        student_id: Student primary key.
        filters: Validated filters. Text matches literally, term_id and grades match exactly.

    Returns:
        Page envelope ordered by descending year and semester, then the requested sort and enrollment ID.
    """
    conditions, params = ["student_id = ?", "is_current = 0"], [student_id]
    for column, value in (
        ("LOWER(course_code)", filters.course_code), ("LOWER(title)", filters.course_title),
        ("CONVERT(VARCHAR(12), academic_year * 10 + semester)", filters.term),
    ):
        if value:
            conditions.append(f"{column} LIKE LOWER(?)")
            params.append(literal_pattern(value))
    for column in ("term_id", "progress_score", "final_score", "letter_grade"):
        value = getattr(filters, column)
        if value is not None:  # Zero is a valid score.
            conditions.append(f"{column} = ?")
            params.append(value)
    return fetch_page("""
        SELECT enrollment_id AS id, enrollment_id, class_request_id, term_id, academic_year, semester,
               course_code, title, credit, class_code, status, progress_score, final_score, letter_grade,
               registered_at, d.name AS department_name
        FROM dbo.vw_StudentTranscript h
        JOIN (SELECT c.course_code AS code, dept.name FROM dbo.Courses c
              JOIN dbo.Departments dept ON dept.id = c.department_id) d ON d.code = h.course_code
        WHERE """ + " AND ".join(conditions),
        filters.limit, filters.offset, *params, sort="history_" + filters.sort)
