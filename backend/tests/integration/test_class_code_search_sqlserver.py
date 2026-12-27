"""Run with CLASS_SEARCH_SQL_TESTS=1 after Trí integrates the shared list predicate."""

import os

import pytest

from app.shared.database.transaction import transaction_cursor
from test_course_requests_sqlserver import get
from test_registration_sqlserver import offering, pytestmark, section, select, term  # noqa: F401


@pytest.mark.skipif(os.getenv("CLASS_SEARCH_SQL_TESTS") != "1", reason="requires shared search patch")
def test_class_code_search(term):
    parent = offering(term)
    target = section(parent)
    request = select(9, term, parent, target)
    with transaction_cursor() as cur:
        code = cur.execute("SELECT class_code FROM dbo.CourseClasses WHERE id=?", target).fetchval()
    params = dict(term_id=term, q=code.upper(), limit=1, sort="code")
    path = "/class-requests"
    page = get(9, path, **params)
    assert page["total"] == 1 and page["items"][0]["id"] == request
    assert get(9, path, **params, offset=1) == dict(total=1, items=[], limit=1, offset=1)
    assert get(10, path, **params)["total"] == 0
    assert get(9, "/course-requests", **params)["total"] == 0
    for q in ("%", "_", "["):
        assert get(9, path, term_id=term, q=q)["total"] == 0
