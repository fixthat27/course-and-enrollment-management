from importlib import import_module
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.main import app
from app.modules.courses.catalog import repository as catalog_repository, service as catalog_service
from app.modules.courses.catalog.schemas import CourseCreate, CourseUpdate
from app.modules.courses.offerings import repository as offering_repository
from app.modules.courses.participation import service as participation_service


class_service = import_module("app.modules.courses.class.service")
class_schemas = import_module("app.modules.courses.class.schemas")
CourseClassCreate = class_schemas.CourseClassCreate
CourseClassUpdate = class_schemas.CourseClassUpdate


def test_create_course_duplicate_code():
    payload = CourseCreate(
        course_code="IT3011",
        title="Database Lab",
        credits=3,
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
            credits=10,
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


def test_catalog_endpoint_combines_filters_without_changing_response_shape():
    filters = {
        "course_code": "IT30",
        "course_title": "Database",
        "department_name": "Computer Science",
        "lecturer_name": "Nguyễn Văn An",
    }
    with patch.object(catalog_repository, "get_all_courses", return_value=[]) as query:
        response = TestClient(app).get("/api/v1/courses", params=filters)
    assert response.status_code == 200
    assert response.json() == []
    query.assert_called_once_with("IT30", "Database", "Computer Science", "Nguyễn Văn An")


def test_lecturer_name_over_max_length_is_rejected_before_query():
    with patch.object(catalog_repository, "get_all_courses") as query:
        response = TestClient(app).get("/api/v1/courses", params={"lecturer_name": "a" * 256})
    assert response.status_code == 422
    query.assert_not_called()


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


def test_offering_collection_reaches_the_offering_router():
    filters = {"course_code": "it", "course_title": "liệu", "department_name": "trường", "term": "26"}
    with patch.object(offering_repository, "get_offerings", return_value=[]) as query:
        response = TestClient(app).get("/api/v1/courses/offerings", params=filters)

    assert response.status_code == 200
    assert response.json() == []
    query.assert_called_once_with("it", "liệu", "trường", "26")


@pytest.mark.parametrize("method, payload", [
    ("post", {"course_code": "IT3011", "course_name": "Cơ sở dữ liệu", "term": 20261}),
    ("post", {"course_id": 1}),
    ("post", {"course_id": "invalid", "term_id": 1}),
    ("patch", {"term_id": None}),
    ("patch", {"status": "Invalid"}),
    ("patch", {"status": "Open", "class_count": 10}),
])
def test_invalid_offering_fields_return_422(method, payload):
    path = "/api/v1/courses/offerings" if method == "post" else "/api/v1/courses/offerings/1"
    assert TestClient(app).request(method, path, json=payload).status_code == 422


def test_unknown_offering_is_distinct_from_an_empty_schedule():
    with patch.object(offering_repository, "get_course_offering_by_id", return_value=None):
        with pytest.raises(ValueError, match="offering not found"):
            class_service.list_classes_by_offering(999)


@pytest.mark.parametrize("ids,titles", [
    (["1", "2"], ["One"]), (["1", "01"], ["One", "One"]),
    (["abc"], ["One"]), (["2147483648"], ["One"]),
])
def test_participation_rejects_invalid_pairs_before_opening_transaction(ids, titles):
    with patch.object(participation_service, "transaction_cursor") as transaction:
        response = TestClient(app).post(
            "/api/v1/courses/lecturer-participations",
            json={"lecturer": "Lecturer", "course_id": ids, "course_name": titles},
        )
    assert response.status_code == 422
    transaction.assert_not_called()
