"""Paged projections of the Manager reporting views."""

from app.shared.repository import fetch_page


_REPORTS = {
    "capacity": ("vw_ReportClassCapacity", "class_id", "id"),
    "demand": ("vw_ReportCourseDemand", "offering_id", "demand"),
    "enrollments": ("vw_ReportEnrollments", "enrollment_id", "id"),
    "workload": ("vw_ReportLecturerWorkload", "lecturer_id", "full_name"),
    "statistics": ("vw_ReportGradeStatistics", "class_id", "id"),
    "rankings": ("vw_ReportGradeRankings", "student_id", "score"),
}


def report_page(report, term_id, limit, offset, status=None):
    """Filter one allowlisted view after calculating its term-wide aggregates.

    Args:
        report: Code-owned report key.
        term_id: Required academic period.
        limit: Maximum rows.
        offset: Number of rows to skip.
        status: Optional enrollment status.
    Returns:
        Stable page and total, including on empty pages.
    """
    view, key, order = _REPORTS[report]
    query = f"SELECT {key} AS id, * FROM dbo.{view} WHERE term_id = ?"
    params = [term_id]
    if status is not None:
        query += " AND status = ?"
        params.append(status)
    return fetch_page(query, limit, offset, *params, sort=order)
