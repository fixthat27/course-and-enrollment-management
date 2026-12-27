from importlib import import_module
import re
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pyodbc
import pytest

from app.main import app
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository as accounts
from app.modules.courses.catalog import repository as catalog_repository, service as catalog_service
from app.modules.courses.catalog.schemas import CourseCreate, CourseUpdate
from app.modules.courses.offerings import repository as offering_repository
from app.modules.courses.participation import service as participation_service


class_service = import_module("app.modules.courses.class.service")
class_schemas = import_module("app.modules.courses.class.schemas")
CourseClassCreate = class_schemas.CourseClassCreate
CourseClassUpdate = class_schemas.CourseClassUpdate


@pytest.fixture
def manager(monkeypatch):
    monkeypatch.setattr(accounts, "get_user_by_id", lambda key: {"id": key, "role": "Manager", "status": "Active"})
    with TestClient(app, headers={"Authorization": f"Bearer {create_access_token(1)}"}) as client:
        yield client


def test_create_course_duplicate_code():
    payload = CourseCreate(
        course_code="IT3011",
        title="Database Lab",
        credits=3, progress_weight=0.4, final_weight=0.6,
        department_id=1,
    )
    with (
        patch.object(catalog_repository, "get_course_by_code", return_value={"id": 1}) as lookup,
        patch.object(catalog_repository, "create_course") as insert,
    ):
        with pytest.raises(ValueError, match="Course code 'IT3011' already exists"):
            catalog_service.create_course(payload)
    lookup.assert_called_once_with("IT3011")
    insert.assert_not_called()


def test_course_validation_credits():
    with pytest.raises(ValidationError):
        # credits must be between 0 and 5
        CourseCreate(
            course_code="IT9999",
            title="Overloaded Course",
            credits=10, progress_weight=0.4, final_weight=0.6,
            department_id=1,
        )


@pytest.mark.parametrize("field", ["course_code", "title", "credits", "department_id", "status"])
def test_patch_rejects_explicit_null_in_required_course_fields(field):
    with pytest.raises(ValidationError):
        CourseUpdate.model_validate({field: None})


def test_patch_distinguishes_omitted_description_from_null():
    assert CourseUpdate(title="Updated").model_dump(exclude_unset=True) == {"title": "Updated"}
    assert CourseUpdate(description=None).model_dump(exclude_unset=True) == {"description": None}


@pytest.mark.parametrize("changes", [
    {"capacity": 0}, {"capacity": 801}, {"start_time": "24:00"},
    {"end_time": "09:00"}, {"end_time": "08:59"},
])
def test_class_validation_matches_sql_schedule_and_capacity(changes):
    data = dict(course_offering_id=1, class_code="C1", lecturer="Lecturer", room="R1",
                day_of_week="Monday", start_time="09:00", end_time="10:00", capacity=1)
    with pytest.raises(ValidationError):
        CourseClassCreate.model_validate({**data, **changes})
    assert CourseClassUpdate(capacity=800).capacity == 800


def test_catalog_endpoint_combines_filters_without_changing_response_shape(manager):
    filters = {
        "course_code": "IT30",
        "course_title": "Database",
        "department_name": "Computer Science",
    }
    with patch.object(catalog_repository, "get_all_courses", return_value=[]) as query:
        response = manager.get("/api/v1/courses", params=filters)
    assert response.status_code == 200
    assert response.json() == []
    query.assert_called_once_with("IT30", "Database", "Computer Science",
                                  active_only=False, q=None, department_id=None, sort="department")


def test_catalog_no_longer_exposes_exact_lecturer_filter():
    operation = app.openapi()["paths"]["/api/v1/courses"]["get"]
    assert "lecturer_name" not in {p["name"] for p in operation["parameters"]}


def test_course_feature_routes_have_distinct_tags():
    paths = app.openapi()["paths"]
    expected_routes = {
        "": "Courses",
        "/{course_id}": "Courses",
        "/offerings": "Course Offerings",
        "/offerings/{course_offering_id}": "Course Offerings",
        "/classes": "Course Classes",
        "/classes/{class_id}": "Course Classes",
        "/lecturer-participations": "Lecturer Participations",
        "/lecturer-participations/{participation_id}": "Lecturer Participations",
        "/terms/{term_id}": "Terms",
    }
    for path, tag in expected_routes.items():
        for operation in paths[f"/api/v1/courses{path}"].values():
            assert operation["tags"] == [tag]


def test_offering_collection_reaches_the_offering_router(manager):
    filters = {"course_code": "it", "course_title": "liệu", "department_name": "trường", "term": "26"}
    with patch.object(offering_repository, "get_offerings", return_value=[]) as query:
        response = manager.get("/api/v1/courses/offerings", params=filters)

    assert response.status_code == 200
    assert response.json() == []
    query.assert_called_once_with("it", "liệu", "trường", "26", open_only=False, student_id=None, sort="department")


@pytest.mark.parametrize("method, payload", [
    ("post", {"course_code": "IT3011", "course_name": "Cơ sở dữ liệu", "term": 20261}),
    ("post", {"course_id": 1}),
    ("post", {"course_id": "invalid", "term_id": 1}),
    ("patch", {"term_id": None}),
    ("patch", {"status": "Invalid"}),
    ("patch", {"status": "Open", "class_count": 10}),
])
def test_invalid_offering_fields_return_422(manager, method, payload):
    path = "/api/v1/courses/offerings" if method == "post" else "/api/v1/courses/offerings/1"
    assert manager.request(method, path, json=payload).status_code == 422


def test_unknown_offering_is_distinct_from_an_empty_schedule():
    with patch.object(offering_repository, "get_course_offering_by_id", return_value=None):
        with pytest.raises(ValueError, match="offering not found"):
            class_service.list_classes_by_offering(999)


@pytest.mark.parametrize("ids,titles", [
    (["1", "2"], ["One"]), (["1", "01"], ["One", "One"]),
    (["abc"], ["One"]), (["2147483648"], ["One"]),
])
def test_participation_rejects_invalid_pairs_before_opening_transaction(manager, ids, titles):
    with patch.object(participation_service, "transaction_cursor") as transaction:
        response = manager.post(
            "/api/v1/courses/lecturer-participations",
            json={"lecturer": "Lecturer", "course_id": ids, "course_name": titles},
        )
    assert response.status_code == 422
    transaction.assert_not_called()


def test_capacity_deadlock_restarts_the_transaction_before_rechecking_the_class(monkeypatch):
    first, second = MagicMock(), MagicMock()
    connections = iter((first, second))
    monkeypatch.setattr("app.shared.database.transaction.get_connection", lambda: next(connections))
    with patch.object(class_service.repository, "lock_class", side_effect=[
        pyodbc.OperationalError("40001", "deadlock (1205)"), None,
    ]) as lock:
        assert class_service.update_course_class(1, {"capacity": 2}) is None
    assert lock.call_count == 2
    first.rollback.assert_called_once()
    first.commit.assert_not_called()
    second.commit.assert_called_once()


def test_every_catalog_operation_requires_authentication_and_all_writes_require_manager(monkeypatch):
    accounts_by_id = {
        4: {"id": 4, "role": "Lecturer", "status": "Active"},
        9: {"id": 9, "role": "Student", "status": "Active"},
        3: {"id": 3, "role": "Manager", "status": "Suspended"},
    }
    monkeypatch.setattr(accounts, "get_user_by_id", accounts_by_id.get)
    with TestClient(app) as client:
        for path, operations in app.openapi()["paths"].items():
            if not path.startswith(("/api/v1/courses", "/api/v1/departments", "/api/v1/terms", "/api/v1/manager/")):
                continue
            if path.startswith("/api/v1/manager/users"):
                continue
            for method, operation in operations.items():
                assert operation["security"] == [{"HTTPBearer": []}]
                url = re.sub(r"{[^}]+}", "1", path)
                response = client.request(method, url)
                assert response.status_code == 401 and response.json()["error"]["code"] == "UNAUTHENTICATED"
                assert response.headers["www-authenticate"] == "Bearer"
                for user_id in accounts_by_id:
                    if user_id != 3 and method == "get" and "/manager/" not in path:
                        continue
                    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
                    response = client.request(method, url, headers=headers)
                    assert response.status_code == 403, (url, method, response.text)
                    code = "ACCOUNT_SUSPENDED" if user_id == 3 else "FORBIDDEN"
                    assert response.json()["error"]["code"] == code


@pytest.mark.parametrize("path,payload", [
    ("terms", {"semester": 4, "academic_year": 2026}),
    ("departments", {"name": "  "}),
    ("departments", {"name": "Science", "email": "bad"}),
    ("courses", {"course_code": "C1", "title": "Lab", "credit": 0, "progress_weight": 0.4, "final_weight": 0.6, "department_id": 1}),
    ("offerings", {"course_id": 0, "term_id": 1}),
])
def test_manager_input_rejected_before_writing(manager, path, payload):
    response = manager.post("/api/v1/manager/" + path, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_assignment_is_required_and_can_only_change_through_put(manager):
    path = "/api/v1/manager/classes/1"
    assert manager.put(path + "/lecturer", json={"lecturer_id": None}).status_code == 422
    assert manager.patch(path, json={"lecturer_id": 4}).status_code == 422
    assert manager.patch(path, json={}).status_code == 422
    assert manager.get("/api/v1/terms?limit=101").status_code == 422
    assert manager.get("/api/v1/departments?offset=-1").status_code == 422


def test_manager_crud_and_participation_routes_registered():
    methods = {
        re.sub(r"{[^}]+}", "{id}", path): set(operations)
        for path, operations in app.openapi()["paths"].items()
    }
    for resource in ("departments", "terms", "courses", "offerings", "classes"):
        root = "/api/v1/manager/" + resource
        assert methods[root] == {"get", "post"}
        assert methods[root + "/{id}"] == {"get", "patch", "delete"}
    assert methods["/api/v1/manager/courses/{id}/lecturers"] == {"get", "post"}
    assert methods["/api/v1/manager/courses/{id}/lecturers/{id}"] == {"delete"}
    assert methods["/api/v1/manager/classes/{id}/lecturer"] == {"put"}


def test_catalog_sql_diagnostic_is_not_exposed(manager):
    with patch.object(catalog_repository, "get_all_courses", side_effect=pyodbc.Error("sensitive diagnostic")):
        response = manager.get("/api/v1/courses")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "sensitive diagnostic" not in response.text


@pytest.mark.parametrize("weights", [{"progress_weight": 0.5}, {"status": "Inactive"}, {"progress_weight": 0.4}, {"progress_weight": None, "final_weight": 1},
                                     {"progress_weight": -0.1, "final_weight": 1.1},
                                     {"progress_weight": 0.555, "final_weight": 0.445},
                                     {"progress_weight": 0.1, "final_weight": 0.8}])
def test_course_requires_valid_weights_before_insert(manager, weights):
    for path, key in (("/manager/courses", "credit"), ("/courses", "credits")):
        body = {"course_code": "DEMO", "title": "Test", key: 3, "department_id": 1, **weights}
        with patch.object(catalog_repository, "get_course_by_code") as lookup:
            assert manager.post("/api/v1" + path, json=body).status_code == 422
            lookup.assert_not_called()


def test_invalid_sort_and_reports_query(manager):
    assert manager.get("/api/v1/terms", params={"sort": "semester, id"}).status_code == 422
    assert manager.get("/api/v1/manager/reports/grade-statistics").status_code == 422
    assert manager.get("/api/v1/manager/reports/enrollments?term_id=1&status=Bad").status_code == 422


@pytest.mark.parametrize("path", [
    "/courses", "/courses/offerings", "/manager/courses", "/manager/offerings", "/manager/classes",
    "/manager/users", "/courses/1/lecturers", "/manager/courses/1/lecturers",
])
def test_reject_unknown_sort(manager, path):
    assert manager.get("/api/v1" + path, params={"sort": "name, id"}).status_code == 422
