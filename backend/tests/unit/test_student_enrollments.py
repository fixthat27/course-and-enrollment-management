from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.exceptions import ForbiddenError, NotFoundError
from app.main import app
from app.modules.identity.dependencies import get_current_user
from app.modules.student_enrollments import service
from app.modules.student_enrollments.schemas import (
    MyEnrollmentFilterQuery,
    StudentEnrollmentFilterQuery,
)

REPO = "app.modules.student_enrollments.repository"

MANAGER = {"id": 1, "role": "Manager"}
LECTURER = {"id": 10, "role": "Lecturer"}
STUDENT = {"id": 100, "role": "Student"}

FAKE_ENROLLMENT = {
    "id": 1,
    "course_request_id": 1,
    "class_request_id": 1,
    "status": "Completed",
    "progress_score": 8.5,
    "final_score": 9.0,
    "letter_grade": "A",
    "student_id": 100,
    "student_code": "20210001",
    "student_name": "Nguyen Van A",
    "class_id": 5,
    "class_code": "IT3011-01",
    "lecturer_id": 10,
    "course_id": 3,
    "course_code": "IT3011",
    "course_title": "Database Systems",
    "credits": 3,
    "term_id": 2,
    "academic_year": 2025,
    "semester": 1,
}


# ---------- Schema validation ----------

def test_filter_rejects_unknown_status():
    with pytest.raises(ValidationError):
        StudentEnrollmentFilterQuery(status="Passed")


@pytest.mark.parametrize("limit", [0, 201])
def test_filter_rejects_out_of_range_limit(limit):
    with pytest.raises(ValidationError):
        StudentEnrollmentFilterQuery(limit=limit)


# ---------- service.list_enrollments ----------

def test_manager_lists_all_enrollments_without_lecturer_scope():
    with patch(f"{REPO}.get_enrollments", return_value=[FAKE_ENROLLMENT]) as mock_get:
        result = service.list_enrollments(StudentEnrollmentFilterQuery(), MANAGER)

    assert result == [FAKE_ENROLLMENT]
    assert mock_get.call_args.kwargs["lecturer_id"] is None


def test_manager_filters_are_passed_to_repository():
    filters = StudentEnrollmentFilterQuery(
        student_id=100, class_id=5, course_id=3, term_id=2, status="Studying", limit=10, offset=20
    )
    with patch(f"{REPO}.get_enrollments", return_value=[]) as mock_get:
        service.list_enrollments(filters, MANAGER)

    assert mock_get.call_args.kwargs == {
        "student_id": 100,
        "class_id": 5,
        "course_id": 3,
        "term_id": 2,
        "status": "Studying",
        "lecturer_id": None,
        "limit": 10,
        "offset": 20,
    }


def test_lecturer_list_is_scoped_to_own_classes():
    with patch(f"{REPO}.get_enrollments", return_value=[]) as mock_get:
        service.list_enrollments(StudentEnrollmentFilterQuery(), LECTURER)

    assert mock_get.call_args.kwargs["lecturer_id"] == LECTURER["id"]


def test_uppercase_role_is_accepted():
    with patch(f"{REPO}.get_enrollments", return_value=[]):
        assert service.list_enrollments(StudentEnrollmentFilterQuery(), {"id": 1, "role": "MANAGER"}) == []


def test_student_cannot_list_all_enrollments():
    with patch(f"{REPO}.get_enrollments") as mock_get:
        with pytest.raises(ForbiddenError):
            service.list_enrollments(StudentEnrollmentFilterQuery(), STUDENT)
    mock_get.assert_not_called()


# ---------- service.list_my_enrollments ----------

def test_student_lists_only_own_enrollments():
    filters = MyEnrollmentFilterQuery(term_id=2, status="Completed")
    with patch(f"{REPO}.get_enrollments", return_value=[FAKE_ENROLLMENT]) as mock_get:
        result = service.list_my_enrollments(filters, STUDENT)

    assert result == [FAKE_ENROLLMENT]
    assert mock_get.call_args.kwargs["student_id"] == STUDENT["id"]
    assert mock_get.call_args.kwargs["term_id"] == 2
    assert mock_get.call_args.kwargs["status"] == "Completed"


def test_student_with_no_enrollments_gets_empty_list():
    with patch(f"{REPO}.get_enrollments", return_value=[]):
        assert service.list_my_enrollments(MyEnrollmentFilterQuery(), STUDENT) == []


def test_non_student_cannot_use_my_enrollments():
    with pytest.raises(ForbiddenError):
        service.list_my_enrollments(MyEnrollmentFilterQuery(), LECTURER)


# ---------- service.get_enrollment ----------

def test_get_enrollment_not_found():
    with patch(f"{REPO}.get_enrollment_by_id", return_value=None):
        with pytest.raises(NotFoundError, match="was not found"):
            service.get_enrollment(999, MANAGER)


@pytest.mark.parametrize("user", [MANAGER, LECTURER, STUDENT])
def test_get_enrollment_allowed(user):
    with patch(f"{REPO}.get_enrollment_by_id", return_value=FAKE_ENROLLMENT):
        assert service.get_enrollment(1, user) == FAKE_ENROLLMENT


@pytest.mark.parametrize(
    "user",
    [
        {"id": 11, "role": "Lecturer"},   # does not teach this class
        {"id": 101, "role": "Student"},   # not the enrolled student
    ],
)
def test_get_enrollment_forbidden(user):
    with patch(f"{REPO}.get_enrollment_by_id", return_value=FAKE_ENROLLMENT):
        with pytest.raises(ForbiddenError):
            service.get_enrollment(1, user)


# ---------- router (HTTP layer) ----------

@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def _login_as(user: dict):
    app.dependency_overrides[get_current_user] = lambda: user


@pytest.mark.parametrize("suffix", ["", "/me", "/1"])
def test_endpoint_requires_authentication(client, suffix):
    response = client.get(f"/api/v1/student-enrollments{suffix}")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Missing authentication token"}


def test_endpoint_rejects_invalid_status(client):
    _login_as(MANAGER)
    response = client.get("/api/v1/student-enrollments", params={"status": "Passed"})
    assert response.status_code == 422


def test_endpoint_returns_enrollments(client):
    _login_as(MANAGER)
    with patch(f"{REPO}.get_enrollments", return_value=[FAKE_ENROLLMENT]):
        response = client.get("/api/v1/student-enrollments", params={"status": "Completed"})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["class_code"] == "IT3011-01"
    assert body[0]["final_score"] == 9.0


def test_my_endpoint_forbidden_for_lecturer(client):
    _login_as(LECTURER)
    response = client.get("/api/v1/student-enrollments/me")
    assert response.status_code == 403


def test_detail_endpoint_not_found(client):
    _login_as(MANAGER)
    with patch(f"{REPO}.get_enrollment_by_id", return_value=None):
        response = client.get("/api/v1/student-enrollments/999")
    assert response.status_code == 404
