from datetime import datetime, time
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import MagicMock, create_autospec

from fastapi.testclient import TestClient
import pyodbc
import pytest

from app.main import app
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository as identity_repository
from app.modules.registration import repository, service
from app.modules.registration.confirmation import repository as confirmation_repository
from app.modules.registration.course import repository as course_repository
from app.modules.registration.confirmation.service import lock_class_request, lock_course_requests
from app.modules.registration.exceptions import RegistrationError
from app.modules.registration.schemas import RegistrationFilterQuery


class_repository = import_module("app.modules.registration.class.repository")

COURSES = "/api/v1/student/course-requests"
CLASSES = "/api/v1/student/class-requests"
STUDENT = {"id": 101, "role": "STUDENT", "status": "ACTIVE"}
UTC_TIME = datetime(2026, 9, 1, 2)
COURSE = {
    "id": 501, "student_id": 101, "offering_id": 21, "status": "Selected",
    "selected_at": UTC_TIME, "locked_at": None,
}
CLASS = {
    "id": 601, "course_request_id": 501, "student_id": 101, "class_id": 301,
    "status": "Selected", "selected_at": UTC_TIME, "locked_at": None, "has_sibling": False,
}
OFFERING = {"id": 21, "term_id": 3, "credits": 3, "course_status": "Active", "offering_status": "Open"}
CLASS_ROW = {
    "id": 301, "offering_id": 21, "status": "Open", "capacity": 6,
    "day_of_week": 2, "start_time": time(7), "end_time": time(9),
}
ENROLLMENT = {
    "id": 701, "course_request_id": 501, "class_request_id": 601, "status": "Verified",
    "progress_score": None, "final_score": None, "letter_grade": None,
}
COURSE_PROGRESS = {
    "course_request_id": 501, "student_id": 101, "offering_id": 21, "term_id": 3,
    "course_code": "DB01", "title": "Database Systems", "credits": 3, "course_request_status": "Locked",
    "course_selected_at": UTC_TIME.replace(hour=1), "course_locked_at": UTC_TIME,
    "class_request_id": 601, "class_student_id": 101, "class_id": 301,
    "class_offering_id": 21, "class_code": "DB01-01", "class_request_status": "Locked",
    "enrollment_id": 701, "enrollment_status": "Verified",
    "class_request_count": 1, "conflicting_enrollment": False,
}


@pytest.fixture
def db(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr("app.shared.database.transaction.get_connection", lambda: connection)
    return connection


@pytest.fixture
def read_db(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(service, "get_connection", lambda: connection)
    return connection


@pytest.fixture
def repo(db, read_db, monkeypatch):
    mocked = SimpleNamespace()
    for queries in (repository, course_repository, class_repository, confirmation_repository):
        for name, query in vars(queries).items():
            if getattr(query, "__module__", None) == queries.__name__:
                stub = create_autospec(query)
                monkeypatch.setattr(queries, name, stub)
                setattr(mocked, name, stub)
    mocked.window_open.return_value = True
    mocked.get_account.return_value = STUDENT
    mocked.get_student_profile.return_value = {"student_code": "S101", "conflicting_profile": False}
    mocked.course_request_exists.return_value = False
    mocked.student_term_credits.return_value = 0
    mocked.course_request_has_dependents.return_value = False
    mocked.get_offering.return_value = OFFERING
    mocked.get_owned_course_request.return_value = COURSE
    mocked.insert_course_request.return_value = COURSE
    mocked.get_course_request_for_class.return_value = COURSE
    mocked.get_class_request.return_value = CLASS
    mocked.has_schedule_conflict.return_value = False
    mocked.get_class.return_value = CLASS_ROW
    mocked.get_enrollments_for_requests.return_value = []
    mocked.count_class_enrollments.return_value = 3
    mocked.insert_class_request.return_value = CLASS
    mocked.lock_class_request.return_value = {**CLASS, "status": "Locked", "locked_at": UTC_TIME}
    mocked.insert_enrollment.return_value = ENROLLMENT
    return mocked


@pytest.fixture
def client(repo, monkeypatch):
    monkeypatch.setattr(identity_repository, "get_user_by_id", lambda user_id: STUDENT if user_id == 101 else None)
    with TestClient(app) as client:
        client.headers["Authorization"] = f"Bearer {create_access_token(STUDENT['id'])}"
        yield client


def error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code


def confirmation_error(operation, key, status, code):
    with pytest.raises(RegistrationError) as caught:
        operation(101, key)
    assert (caught.value.status_code, caught.value.code) == (status, code)


def use_locked_course(repo):
    locked = {**COURSE, "status": "Locked", "locked_at": UTC_TIME}
    repo.get_owned_course_request.return_value = locked
    repo.get_course_request_for_class.return_value = locked


def test_select_course(client, repo, db):
    response = client.post(COURSES, json={"offering_id": 21})
    assert response.status_code == 201
    assert response.json() == {**COURSE, "selected_at": "2026-09-01T02:00:00Z"}
    repo.insert_course_request.assert_called_once_with(db.cursor.return_value, 101, 21)
    db.commit.assert_called_once()


def test_duplicate_course_request(client, repo):
    repo.course_request_exists.return_value = True
    error(client.post(COURSES, json={"offering_id": 21}), 409, "COURSE_ALREADY_SELECTED")
    repo.insert_course_request.assert_not_called()


def test_concurrent_unique_violation_is_a_conflict(client, repo, db):
    repo.insert_course_request.side_effect = pyodbc.IntegrityError("23000", "UNIQUE constraint (2627)")
    error(client.post(COURSES, json={"offering_id": 21}), 409, "COURSE_ALREADY_SELECTED")
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


@pytest.mark.parametrize(("offering", "status", "code"), [
    (None, 404, "OFFERING_NOT_FOUND"),
    ({**OFFERING, "offering_status": "Close"}, 409, "OFFERING_CLOSED"),
    ({**OFFERING, "course_status": "Inactive"}, 409, "COURSE_INACTIVE"),
])
def test_course_offering_eligibility(client, repo, offering, status, code):
    repo.get_offering.return_value = offering
    error(client.post(COURSES, json={"offering_id": 21}), status, code)
    repo.insert_course_request.assert_not_called()


@pytest.mark.parametrize("profile", [
    None, {"student_code": " ", "conflicting_profile": False},
    {"student_code": "S101", "conflicting_profile": True},
])
def test_missing_or_invalid_profile(client, repo, profile):
    repo.get_student_profile.return_value = profile
    error(client.get(COURSES), 403, "FORBIDDEN")
    repo.list_requests.assert_not_called()


@pytest.mark.parametrize(("role", "status", "code"), [
    ("Manager", "Active", "FORBIDDEN"), ("Lecturer", "Active", "FORBIDDEN"),
    ("Student", "Suspended", "ACCOUNT_SUSPENDED"),
])
def test_non_student_or_suspended_account(client, repo, monkeypatch, role, status, code):
    monkeypatch.setattr(identity_repository, "get_user_by_id",
                        lambda _: {**STUDENT, "role": role, "status": status})
    error(client.get(CLASSES), 403, code)
    repo.get_account.assert_not_called()


def test_suspension_after_token_lookup(client, repo):
    repo.get_account.return_value = {**STUDENT, "status": "Inactive"}
    error(client.post(COURSES, json={"offering_id": 21}), 403, "ACCOUNT_SUSPENDED")
    repo.get_student_profile.assert_not_called()


@pytest.mark.parametrize("credentials", ["missing", "invalid", "unknown-user"])
def test_authentication_is_required(client, credentials):
    client.headers.pop("Authorization")
    if credentials != "missing":
        token = create_access_token(999) if credentials == "unknown-user" else "invalid"
        client.headers["Authorization"] = f"Bearer {token}"
    response = client.get(COURSES)
    error(response, 401, "UNAUTHENTICATED")
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_ownership_checks_return_404(client, repo, db):
    repo.get_owned_course_request.return_value = None
    repo.get_course_request_for_class.return_value = None
    error(client.delete(f"{COURSES}/999"), 404, "RESOURCE_NOT_FOUND")
    error(client.post(CLASSES, json={"course_request_id": 999, "class_id": 301}), 404, "RESOURCE_NOT_FOUND")
    error(client.patch(f"{CLASSES}/999", json={"class_id": 301}), 404, "RESOURCE_NOT_FOUND")
    confirmation_error(lock_class_request, 999, 404, "RESOURCE_NOT_FOUND")
    repo.get_owned_course_request.assert_called_with(db.cursor.return_value, 101, 999)
    repo.get_course_request_for_class.assert_called_with(db.cursor.return_value, 101, 999)


def test_course_progress_and_empty_page(client, repo, read_db):
    repo.student_term_credits.return_value = 18
    repo.list_requests.return_value = {"items": [COURSE_PROGRESS], "total": 1, "limit": 5, "offset": 0}
    response = client.get(COURSES, params={"term_id": 3, "limit": 5})
    assert response.status_code == 200
    assert response.json() == {"items": [{
        "course_request_id": 501, "offering_id": 21, "term_id": 3, "course_code": "DB01", "title": "Database Systems", "credits": 3,
        "status": "Locked", "selected_at": "2026-09-01T01:00:00Z", "locked_at": "2026-09-01T02:00:00Z",
        "course_request_status": "Locked", "course_locked_at": "2026-09-01T02:00:00Z",
        "class_request_id": 601, "class_id": 301, "class_code": "DB01-01",
        "class_request_status": "Locked", "enrollment_id": 701, "enrollment_status": "Verified",
    }], "total": 1, "limit": 5, "offset": 0, "term_credits": 18}
    repo.list_requests.assert_called_once_with(
        read_db.cursor.return_value, 101, RegistrationFilterQuery(term_id=3, limit=5), classes=False,
    )

    repo.list_requests.return_value = {"items": [], "total": 1, "limit": 5, "offset": 5}
    response = client.get(COURSES, params={"term_id": 3, "limit": 5, "offset": 5})
    assert response.json() == {"items": [], "total": 1, "limit": 5, "offset": 5, "term_credits": 18}


def test_term_credits_need_an_explicit_term(client, repo):
    repo.list_requests.return_value = {"items": [], "total": 0, "limit": 20, "offset": 0}
    assert client.get(COURSES, params={"term": "20261"}).json()["term_credits"] is None
    assert "term_credits" not in client.get(CLASSES, params={"term_id": 3}).json()
    repo.student_term_credits.assert_not_called()


@pytest.mark.parametrize("current,credits,status", [(22, 3, 201), (25, 0, 201), (23, 3, 409), (25, 1, 409)])
def test_credit_limit_boundary(client, repo, current, credits, status):
    repo.student_term_credits.return_value = current
    repo.get_offering.return_value = {**OFFERING, "credits": credits}
    response = client.post(COURSES, json={"offering_id": 21})
    if status == 201:
        assert response.status_code == 201
        return
    error(response, 409, "CREDIT_LIMIT_EXCEEDED")
    assert response.json()["error"]["details"] == {"limit": 25, "term_credits": current, "course_credits": credits}
    repo.insert_course_request.assert_not_called()


def test_course_progress_keeps_null_timestamps_and_missing_class(client, repo):
    repo.list_requests.return_value = {
        "items": [{
            **COURSE_PROGRESS, "course_request_status": "Selected",
            "course_selected_at": None, "course_locked_at": None, "class_request_count": 0,
            "class_request_id": None, "class_id": None, "class_code": None,
            "class_request_status": None, "enrollment_id": None, "enrollment_status": None,
        }],
        "total": 1, "limit": 20, "offset": 0,
    }
    response = client.get(COURSES)
    assert response.status_code == 200
    assert response.json()["items"][0] == {
        "course_request_id": 501, "offering_id": 21, "term_id": 3, "course_code": "DB01", "title": "Database Systems", "credits": 3,
        "status": "Selected", "selected_at": None, "locked_at": None,
        "course_request_status": "Selected", "course_locked_at": None,
        "class_request_id": None, "class_request_status": None, "class_id": None, "class_code": None,
        "enrollment_id": None, "enrollment_status": None,
    }


def test_list_class_requests_preserves_nullable_selected_at(client, repo, read_db):
    repo.list_requests.return_value = {
        "items": [{
            **CLASS, "term_id": 3, "class_code": "DB01-01", "class_request_count": 1,
            "conflicting_enrollment": False, "enrollment_id": None, "course_request_status": "Locked",
            "offering_id": 21, "class_offering_id": 21, "class_student_id": 101,
            "class_request_id": 601, "class_request_status": "Selected", "selected_at": None,
        }],
        "total": 1, "limit": 20, "offset": 0,
    }
    response = client.get(CLASSES, params={"term_id": 3})
    assert response.status_code == 200
    assert response.json()["items"] == [{
        "id": 601, "course_request_id": 501, "class_id": 301, "status": "Selected",
        "class_code": "DB01-01", "term_id": 3, "selected_at": None, "locked_at": None,
    }]
    repo.list_requests.assert_called_once_with(
        read_db.cursor.return_value, 101, RegistrationFilterQuery(term_id=3), classes=True,
    )


@pytest.mark.parametrize("path", [COURSES, CLASSES])
def test_list_uses_shared_student_lock_and_never_commits(client, repo, read_db, db, path):
    repo.list_requests.return_value = {"items": [], "total": 0, "limit": 20, "offset": 0}
    assert client.get(path).status_code == 200
    repo.get_student_profile.assert_called_once_with(read_db.cursor.return_value, 101, write=False)
    db.cursor.assert_not_called()
    read_db.commit.assert_not_called()
    read_db.close.assert_called_once()


def test_student_lock_modes():
    cursor = MagicMock()
    repository.get_student_profile(cursor, 101)
    repository.get_student_profile(cursor, 101, write=True)
    read_sql, write_sql = [call.args[0] for call in cursor.execute.call_args_list]
    assert "WITH (HOLDLOCK)" in read_sql
    assert "WITH (XLOCK, HOLDLOCK)" in write_sql


@pytest.mark.parametrize("change", [
    {"class_request_count": 2}, {"conflicting_enrollment": True},
    {"class_student_id": 102}, {"class_offering_id": 22},
    {"class_request_status": "Selected"}, {"enrollment_id": None},
])
def test_course_progress_reports_inconsistent_relationships(client, repo, change):
    repo.list_requests.return_value = {
        "items": [{**COURSE_PROGRESS, **change}], "total": 1, "limit": 20, "offset": 0,
    }
    error(client.get(COURSES), 500, "DATA_INTEGRITY_ERROR")


def test_pagination_sql_filters_before_applying_page():
    cursor = MagicMock()
    cursor.fetchone.return_value = (12,)
    cursor.fetchall.return_value = []
    assert repository.list_requests(cursor, 101, RegistrationFilterQuery(term_id=3, limit=5, offset=20)) == {
        "items": [], "total": 12, "limit": 5, "offset": 20,
    }
    (count, *count_params), (page, *params) = [call.args for call in cursor.execute.call_args_list]
    assert "COUNT(*)" in count
    for statement in (count, page):
        assert "cr.student_id = ?" in statement and "o.term_id = ?" in statement
    assert count_params == [101, 3]
    assert params == [101, 3, 20, 5]
    assert "ORDER BY d.name, c.course_code, cr.id OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" in page
    assert "cr.selected_at AS course_selected_at" in page
    assert "p.course_selected_at" in page
    assert "e.course_request_id = p.course_request_id AND e.class_request_id = xr.id" in page
    assert "other.course_request_id = p.course_request_id OR other.class_request_id = xr.id" in page


def test_term_lock_is_scoped_and_idempotent(client, repo, db):
    repo.lock_course_requests_by_term.side_effect = [[501], []]
    assert lock_course_requests(101, 3) == {
        "term_id": 3, "locked_count": 1, "locked_request_ids": [501],
    }
    assert lock_course_requests(101, 3) == {
        "term_id": 3, "locked_count": 0, "locked_request_ids": [],
    }
    repo.lock_course_requests_by_term.assert_called_with(db.cursor.return_value, 101, 3)
    assert db.commit.call_count == 2


@pytest.mark.parametrize("number,status,code", [
    (51201, 404, "RESOURCE_NOT_FOUND"), (51202, 404, "RESOURCE_NOT_FOUND"),
    (51203, 500, "DATA_INTEGRITY_ERROR"), (51204, 409, "COURSE_INACTIVE"),
    (51205, 409, "OFFERING_CLOSED"), (51206, 409, "CREDIT_LIMIT_EXCEEDED"),
])
def test_term_lock_translates_procedure_errors_and_rolls_back(client, repo, db, number, status, code):
    repo.lock_course_requests_by_term.side_effect = pyodbc.ProgrammingError("42000", f"private diagnostic ({number})")
    confirmation_error(lock_course_requests, 3, status, code)
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


def test_term_lock_retries_deadlocks_and_keeps_unknown_errors(client, repo, db):
    repo.lock_course_requests_by_term.side_effect = [pyodbc.OperationalError("40001", "deadlock (1205)"), [501]]
    assert lock_course_requests(101, 3)["locked_count"] == 1
    repo.lock_course_requests_by_term.side_effect = pyodbc.ProgrammingError("42000", "other failure (208)")
    with pytest.raises(pyodbc.ProgrammingError):
        lock_course_requests(101, 3)


def test_locked_course_cannot_be_removed(client, repo):
    use_locked_course(repo)
    error(client.delete(f"{COURSES}/501"), 409, "REQUEST_LOCKED")
    repo.delete_course_request.assert_not_called()


def test_delete_selected_course(client, repo):
    repo.delete_course_request.return_value = True
    response = client.delete(f"{COURSES}/501")
    assert response.status_code == 204
    assert response.content == b""


def test_select_class_requires_locked_course(client, repo):
    error(client.post(CLASSES, json={"course_request_id": 501, "class_id": 301}), 409, "COURSE_REQUEST_NOT_LOCKED")
    repo.insert_class_request.assert_not_called()


def test_select_class_rejects_other_offering(client, repo):
    use_locked_course(repo)
    repo.get_class_request.return_value = None
    repo.get_class.return_value = {**CLASS_ROW, "offering_id": 12}
    error(client.post(CLASSES, json={"course_request_id": 501, "class_id": 301}), 409, "CLASS_OFFERING_MISMATCH")
    repo.insert_class_request.assert_not_called()


def test_only_one_class_request_per_course_request(client, repo):
    use_locked_course(repo)
    error(client.post(CLASSES, json={"course_request_id": 501, "class_id": 302}), 409, "CLASS_ALREADY_SELECTED")
    repo.insert_class_request.assert_not_called()


def test_select_class_creates_no_enrollment(client, repo, db):
    use_locked_course(repo)
    repo.get_class_request.return_value = None
    # Occupancy includes Dropped enrollments; a seat is still free.
    repo.count_class_enrollments.return_value = 4
    response = client.post(CLASSES, json={"course_request_id": 501, "class_id": 301})
    assert response.status_code == 201
    assert response.json() == {
        "id": 601, "course_request_id": 501, "class_id": 301, "status": "Selected",
        "selected_at": "2026-09-01T02:00:00Z", "locked_at": None,
    }
    repo.insert_class_request.assert_called_once_with(db.cursor.return_value, 501, 101, 301)
    repo.insert_enrollment.assert_not_called()


def test_replace_class_refreshes_timestamp(client, repo, db):
    use_locked_course(repo)
    repo.get_class.side_effect = lambda _, class_id: {**CLASS_ROW, "id": class_id}
    repo.replace_class_request.return_value = {**CLASS, "class_id": 302, "selected_at": UTC_TIME.replace(hour=3)}
    response = client.patch(f"{CLASSES}/601", json={"class_id": 302})
    assert response.status_code == 200
    assert response.json()["selected_at"] == "2026-09-01T03:00:00Z"
    assert response.json()["class_id"] == 302
    repo.replace_class_request.assert_called_once_with(db.cursor.return_value, 601, 302)


def test_locked_class_cannot_be_replaced_or_removed(client, repo):
    use_locked_course(repo)
    locked = {**CLASS, "status": "Locked", "locked_at": UTC_TIME}
    repo.get_class_request.return_value = locked
    error(client.patch(f"{CLASSES}/601", json={"class_id": 302}), 409, "REQUEST_LOCKED")
    error(client.delete(f"{CLASSES}/601"), 409, "REQUEST_LOCKED")
    repo.replace_class_request.assert_not_called()
    repo.delete_class_request.assert_not_called()


def test_delete_selected_class(client, repo):
    use_locked_course(repo)
    repo.delete_class_request.return_value = True
    response = client.delete(f"{CLASSES}/601")
    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.parametrize(("class_status", "occupancy", "status", "code"), [
    ("Closed", 0, 409, "CLASS_CLOSED"),
    ("Open", 6, 409, "CLASS_FULL"),
])
def test_class_availability_is_rechecked_at_lock(client, repo, class_status, occupancy, status, code):
    use_locked_course(repo)
    repo.get_class.return_value = {**CLASS_ROW, "status": class_status}
    repo.count_class_enrollments.return_value = occupancy
    confirmation_error(lock_class_request, 601, status, code)
    repo.lock_class_request.assert_not_called()
    repo.insert_enrollment.assert_not_called()


def test_class_lock_and_retry_share_one_transaction_each(client, repo, db):
    use_locked_course(repo)
    response = lock_class_request(101, 601)
    assert response["class_request"]["status"] == "Locked"
    assert response["enrollment"] == ENROLLMENT
    repo.lock_class_request.assert_called_once_with(db.cursor.return_value, 601)
    repo.insert_enrollment.assert_called_once_with(db.cursor.return_value, 501, 601)
    db.commit.assert_called_once()

    db.reset_mock()
    repo.get_class_request.return_value = repo.lock_class_request.return_value
    repo.get_enrollments_for_requests.return_value = [ENROLLMENT]
    repo.get_class.return_value = {**CLASS_ROW, "status": "Closed"}
    assert lock_class_request(101, 601) == response
    repo.has_schedule_conflict.assert_called_once_with(db.cursor.return_value, 101, 3, CLASS_ROW, 601, False)
    repo.lock_class_request.assert_called_once()
    repo.insert_enrollment.assert_called_once()
    db.commit.assert_called_once()


def test_internal_enrollment_write_failure_rolls_back(client, repo, db):
    use_locked_course(repo)
    repo.insert_enrollment.side_effect = pyodbc.IntegrityError("23000", "private SQL diagnostic (547)")
    with pytest.raises(pyodbc.IntegrityError):
        lock_class_request(101, 601)
    repo.lock_class_request.assert_called_once_with(db.cursor.return_value, 601)
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
    db.cursor.return_value.close.assert_called_once()
    db.close.assert_called_once()


def test_deadlock_retries_the_whole_class_lock(client, repo, db):
    use_locked_course(repo)
    repo.insert_enrollment.side_effect = [pyodbc.OperationalError("40001", "deadlock (1205)"), ENROLLMENT]
    assert lock_class_request(101, 601)["enrollment"] == ENROLLMENT
    assert repo.lock_class_request.call_count == 2
    assert repo.get_account.call_count == 2
    db.rollback.assert_called_once()
    db.commit.assert_called_once()


@pytest.mark.parametrize(("request_status", "enrollments"), [
    ("Selected", [ENROLLMENT]),
    ("Locked", []),
    ("Locked", [{**ENROLLMENT, "course_request_id": 700}]),
    ("Locked", [{**ENROLLMENT, "class_request_id": 700}]),
    ("Locked", [ENROLLMENT, {**ENROLLMENT, "id": 702}]),
])
def test_inconsistent_existing_enrollments_are_not_repaired(client, repo, request_status, enrollments):
    use_locked_course(repo)
    request = {**CLASS, "status": request_status, "locked_at": UTC_TIME if request_status == "Locked" else None}
    repo.get_class_request.return_value = request
    repo.get_enrollments_for_requests.return_value = enrollments
    confirmation_error(lock_class_request, 601, 500, "DATA_INTEGRITY_ERROR")
    repo.insert_enrollment.assert_not_called()


@pytest.mark.parametrize("request_changes", [
    {"has_sibling": True},
    {"student_id": 102},
])
def test_bad_class_relationship_is_rejected(client, repo, request_changes):
    use_locked_course(repo)
    repo.get_class_request.return_value = {**CLASS, **request_changes}
    confirmation_error(lock_class_request, 601, 500, "DATA_INTEGRITY_ERROR")
    repo.insert_enrollment.assert_not_called()


@pytest.mark.parametrize(("method", "path", "payload"), [
    ("post", COURSES, {}),
    ("post", COURSES, {"offering_id": 0}),
    ("post", COURSES, {"offering_id": True}),
    ("post", COURSES, {"offering_id": 2_147_483_648}),
    ("post", COURSES, {"offering_id": 21, "student_id": 102}),
    ("post", CLASSES, {"course_request_id": 501, "class_id": 301, "status": "Locked"}),
    ("patch", f"{CLASSES}/601", {"class_id": None}),
    ("patch", f"{CLASSES}/601", {"class_id": 302, "selected_at": None}),
    ("delete", f"{COURSES}/0", None),
    ("get", f"{COURSES}?limit=101", None),
    ("get", f"{COURSES}?q=" + "x" * 256, None),
    ("get", f"{CLASSES}?offset=-1", None),
    ("get", f"{CLASSES}?student_id=102", None),
])
def test_invalid_input(client, repo, method, path, payload):
    request = getattr(client, method)
    response = request(path, json=payload) if payload is not None else request(path)
    error(response, 422, "VALIDATION_ERROR")
    repo.get_account.assert_not_called()


def test_registration_operations_are_in_openapi_with_bearer_auth(client):
    paths = client.get("/openapi.json").json()["paths"]
    expected = {
        "/api/v1/offerings/{offering_id}/classes": {"get"},
        COURSES: {"get", "post"}, f"{COURSES}/{{id}}": {"delete"},
        CLASSES: {"get", "post"}, f"{CLASSES}/{{id}}": {"patch", "delete"},
    }
    for path, methods in expected.items():
        assert set(paths[path]) == methods
        for method in methods:
            assert paths[path][method]["security"] == [{"HTTPBearer": []}]
    assert f"{COURSES}/lock" not in paths
    assert f"{CLASSES}/{{id}}/lock" not in paths


@pytest.mark.parametrize("missing", [None, "day_of_week", "start_time", "end_time"])
def test_schedule_conflict_prevents_confirmation(client, repo, db, missing):
    use_locked_course(repo)
    if missing:
        repo.get_class.return_value = {**CLASS_ROW, missing: None}
    else:
        repo.has_schedule_conflict.return_value = True
    confirmation_error(lock_class_request, 601, 409, "SCHEDULE_CONFLICT")
    repo.lock_class_request.assert_not_called()
    repo.insert_enrollment.assert_not_called()
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


SCHEDULE = "/api/v1/offerings/21/classes"


@pytest.mark.parametrize("role", ["STUDENT", "LECTURER", "MANAGER"])
def test_schedule_respects_role_and_returns_optional_lecturer(client, repo, monkeypatch, role):
    monkeypatch.setattr(identity_repository, "get_user_by_id", lambda _: {**STUDENT, "role": role})
    module = import_module("app.modules.registration.class.service")
    monkeypatch.setattr(module, "get_course_offering_by_id", lambda _: OFFERING)
    repo.offering_class_page.return_value = {
        "items": [{**CLASS_ROW, "class_code": "A", "lecturer_id": None, "lecturer_name": None,
                   "room": "R1", "enrolled_count": 0, "remaining_seats": 6}],
        "total": 1, "limit": 20, "offset": 0,
    }
    response = client.get(SCHEDULE)
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["lecturer_name"] is None and item["remaining_seats"] == 6
    assert item["start_time"] == "07:00:00"
    repo.offering_class_page.assert_called_once_with(21, role == "MANAGER", 20, 0)


def test_missing_offering_and_empty_schedule_are_distinct(client, repo, monkeypatch):
    module = import_module("app.modules.registration.class.service")
    monkeypatch.setattr(module, "get_course_offering_by_id", lambda _: None)
    error(client.get(SCHEDULE), 404, "RESOURCE_NOT_FOUND")
    repo.offering_class_page.assert_not_called()
    monkeypatch.setattr(module, "get_course_offering_by_id", lambda _: OFFERING)
    page = {"items": [], "total": 0, "limit": 100, "offset": 10}
    repo.offering_class_page.return_value = page
    assert client.get(SCHEDULE + "?limit=100&offset=10").json() == page
    repo.offering_class_page.assert_called_once_with(21, False, 100, 10)


@pytest.mark.parametrize("query", ["limit=101", "limit=0", "offset=-1"])
def test_schedule_rejects_invalid_page(client, repo, query):
    error(client.get(SCHEDULE + "?" + query), 422, "VALIDATION_ERROR")
    repo.offering_class_page.assert_not_called()


def test_schedule_requires_authentication(client, repo):
    client.headers.pop("Authorization")
    error(client.get(SCHEDULE), 401, "UNAUTHENTICATED")
    repo.offering_class_page.assert_not_called()


@pytest.mark.parametrize("operation", ["create", "replace"])
@pytest.mark.parametrize("changes,occupancy,code", [
    ({"offering_id": 22}, 0, "CLASS_OFFERING_MISMATCH"),
    ({"status": "Closed"}, 0, "CLASS_CLOSED"),
    ({}, 6, "CLASS_FULL"),
])
def test_unavailable_target_preserves_selection(client, repo, db, operation, changes, occupancy, code):
    use_locked_course(repo)
    target = {**CLASS_ROW, "id": 302, **changes}
    repo.get_class.side_effect = lambda _, key: target if key == 302 else CLASS_ROW
    repo.count_class_enrollments.return_value = occupancy
    if operation == "create":
        repo.get_class_request.return_value = None
        response = client.post(CLASSES, json={"course_request_id": 501, "class_id": 302})
    else:
        response = client.patch(f"{CLASSES}/601", json={"class_id": 302})
    error(response, 409, code)
    repo.insert_class_request.assert_not_called()
    repo.replace_class_request.assert_not_called()
    db.rollback.assert_called_once()


@pytest.mark.parametrize("changes,code", [
    ({"offering_status": "Closed"}, "OFFERING_CLOSED"),
    ({"course_status": "Inactive"}, "COURSE_INACTIVE"),
])
def test_class_lock_rechecks_parent_eligibility(client, repo, changes, code):
    use_locked_course(repo)
    repo.get_offering.return_value = {**OFFERING, **changes}
    confirmation_error(lock_class_request, 601, 409, code)
    repo.lock_class_request.assert_not_called()
    repo.insert_enrollment.assert_not_called()


@pytest.mark.parametrize("method,path,payload", [
    ("POST", COURSES, {"offering_id": 21}),
    ("DELETE", COURSES + "/501", None),
    ("POST", CLASSES, {"course_request_id": 501, "class_id": 301}),
    ("PATCH", CLASSES + "/601", {"class_id": 301}),
    ("DELETE", CLASSES + "/601", None),
])
def test_expired_window_blocks_student_writes(client, repo, method, path, payload):
    repo.window_open.return_value = False
    if path.startswith(CLASSES):
        use_locked_course(repo)
        if method == "POST":
            repo.get_class_request.return_value = None
    error(client.request(method, path, json=payload), 409, "REGISTRATION_CLOSED")
    for command in (repo.insert_course_request, repo.delete_course_request, repo.insert_class_request,
                    repo.replace_class_request, repo.delete_class_request):
        command.assert_not_called()
