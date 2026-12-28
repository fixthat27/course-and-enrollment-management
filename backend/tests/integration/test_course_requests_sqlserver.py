"""Credit limit, course confirmation and course request search on CEM_Registration_Test.

Uses the same disposable database, opt-in flag and committed fixtures as the registration suite.
"""
from contextlib import closing

from fastapi.testclient import TestClient
import pyodbc
import pytest

from app.main import app
from app.modules.identity.auth.tokens import create_access_token
from app.modules.registration.confirmation.service import lock_course_requests
from app.modules.registration.course.service import create_course_request
from app.modules.registration.exceptions import RegistrationError
from app.shared.database.connection import get_connection
from app.shared.database.transaction import transaction_cursor
from test_registration_sqlserver import offering, pytestmark, race, section, select, term  # noqa: F401

API = "/api/v1/student"
# Seed courses 2 and 5 have 4 credits. Courses 1, 3, 4 and 6 to 19 have 3.


def get(student, path, **params):
    # The client is not entered as a context manager, so the deadline worker never starts.
    client = TestClient(app, headers={"Authorization": f"Bearer {create_access_token(student)}"})
    response = client.get(API + path, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def execute(sql, *params):
    with transaction_cursor() as cursor:
        cursor.execute(sql, *params)


def statuses(student, term_id):
    with transaction_cursor() as cursor:
        return [row[0] for row in cursor.execute("""
            SELECT cr.status FROM dbo.StudentCourseRequests cr
            JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
            WHERE cr.student_id = ? AND o.term_id = ? ORDER BY cr.id
        """, student, term_id)]


def test_two_connections_cannot_exceed_25_credits(term):
    for course in (2, 6, 7, 8, 9, 10, 11):  # 22 credits, part Locked and part Selected
        create_course_request(9, offering(term, course))
        if course == 8:
            lock_course_requests(9, term)
    first, second = offering(term, 12), offering(term, 13)
    results = race(lambda: create_course_request(9, first), lambda: create_course_request(9, second))
    assert results.count("CREDIT_LIMIT_EXCEEDED") == 1
    assert get(9, "/course-requests", term_id=term, limit=1)["term_credits"] == 25
    # Another student has a separate allowance.
    create_course_request(10, first)
    assert get(10, "/course-requests", term_id=term)["term_credits"] == 3
    assert len(lock_course_requests(9, term)["locked_request_ids"]) == 4
    assert lock_course_requests(9, term)["locked_count"] == 0


def test_confirmation_rechecks_credits_and_is_all_or_nothing(term):
    parents = [offering(term, course) for course in range(6, 15)]  # 27 credits, bypassing the service
    for parent in parents:
        execute("""INSERT dbo.StudentCourseRequests (student_id, offering_id, status, selected_at)
                   VALUES (9, ?, 'Selected', SYSUTCDATETIME())""", parent)
    with pytest.raises(RegistrationError) as error:
        lock_course_requests(9, term)
    assert (error.value.status_code, error.value.code) == (409, "CREDIT_LIMIT_EXCEEDED")
    assert set(statuses(9, term)) == {"Selected"}
    execute("DELETE dbo.StudentCourseRequests WHERE student_id = 9 AND offering_id = ?", parents[-1])
    execute("UPDATE dbo.CourseOfferings SET status = 'Closed' WHERE id = ?", parents[0])
    with pytest.raises(RegistrationError) as error:
        lock_course_requests(9, term)
    assert error.value.code == "OFFERING_CLOSED"
    assert set(statuses(9, term)) == {"Selected"}
    execute("UPDATE dbo.CourseOfferings SET status = 'Open' WHERE id = ?", parents[0])
    assert lock_course_requests(9, term)["locked_count"] == 8
    assert set(statuses(9, term)) == {"Locked"}


def test_confirmation_rejects_missing_term_and_draft_dependents(term):
    with pytest.raises(RegistrationError) as error:
        lock_course_requests(9, 2_147_483_647)
    assert error.value.code == "RESOURCE_NOT_FOUND"
    parent = offering(term)
    request = select(9, term, parent, section(parent))
    execute("""UPDATE cr SET status = 'Selected', locked_at = NULL FROM dbo.StudentCourseRequests cr
               JOIN dbo.StudentClassRequests xr ON xr.course_request_id = cr.id WHERE xr.id = ?""", request)
    with pytest.raises(RegistrationError) as error:
        lock_course_requests(9, term)
    assert (error.value.status_code, error.value.code) == (500, "DATA_INTEGRITY_ERROR")
    assert statuses(9, term) == ["Selected"]
    execute("DELETE dbo.StudentClassRequests WHERE id = ?", request)  # Leave no integrity issue behind.


def test_procedure_owns_its_transaction_when_called_directly(term):
    parent = offering(term)
    create_course_request(9, parent)
    with closing(get_connection()) as connection:
        connection.autocommit = True
        cursor = connection.cursor()
        execute("UPDATE dbo.CourseOfferings SET status = 'Closed' WHERE id = ?", parent)
        with pytest.raises(pyodbc.Error, match="51205"):
            cursor.execute("EXEC dbo.sp_LockCourseRequestsByTerm 9, ?", term)
        assert cursor.execute("SELECT @@TRANCOUNT").fetchval() == 0
        assert statuses(9, term) == ["Selected"]
        execute("UPDATE dbo.CourseOfferings SET status = 'Open' WHERE id = ?", parent)
        assert len(cursor.execute("EXEC dbo.sp_LockCourseRequestsByTerm 9, ?", term).fetchall()) == 1
        assert cursor.execute("SELECT @@TRANCOUNT").fetchval() == 0
    assert statuses(9, term) == ["Locked"]


def test_course_request_search_does_not_change_term_credits(term):
    for course in (1, 2, 6):  # IT3011, IT3020, LAB6
        create_course_request(9, offering(term, course))
    page = get(9, "/course-requests", term_id=term, q="it30", limit=1, offset=1)
    assert page["total"] == 2 and page["term_credits"] == 10
    assert [(r["course_code"], r["credits"], r["term_id"]) for r in page["items"]] == [("IT3020", 4, term)]
    assert get(9, "/course-requests", term_id=term, q="Data Structures")["items"][0]["course_code"] == "IT3020"
    for literal in ("%", "_", "[", "' OR 1=1 --"):
        page = get(9, "/course-requests", term_id=term, q=literal)
        assert (page["items"], page["total"], page["term_credits"]) == ([], 0, 10)
    with transaction_cursor() as cursor:
        code = cursor.execute("SELECT academic_year * 10 + semester FROM dbo.Terms WHERE id = ?", term).fetchval()
    page = get(9, "/course-requests", term=str(code))
    assert page["total"] == 3 and page["term_credits"] is None
