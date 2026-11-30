from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.modules.courses import service
from app.modules.courses.schemas import CourseClassCreate, CourseClassUpdate, CourseCreate, CourseUpdate


def test_create_course_duplicate_code():
    payload = CourseCreate(
        course_code="IT3011",
        title="Database Lab",
        credits=3,
        department_id=1,
    )
    with patch("app.modules.courses.repository.get_course_by_code", return_value={"id": 1, "course_code": "IT3011"}):
        with pytest.raises(ValueError, match="Course code 'IT3011' already exists"):
            service.create_course(payload)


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
    with patch("app.modules.courses.repository.get_all_courses", return_value=[]) as query:
        response = TestClient(app).get("/api/v1/courses", params={"q": "_", "department_id": 2, "lecturer_id": 7})
    assert response.status_code == 200
    assert response.json() == []
    query.assert_called_once_with("_", 2, 7)


def test_invalid_lecturer_filter_is_rejected_before_query():
    with patch("app.modules.courses.repository.get_all_courses") as query:
        response = TestClient(app).get("/api/v1/courses?lecturer_id=0")
    assert response.status_code == 422
    query.assert_not_called()


def test_unknown_offering_is_distinct_from_an_empty_schedule():
    with patch("app.modules.courses.repository.get_course_offering_by_id", return_value=None):
        with pytest.raises(ValueError, match="offering not found"):
            service.list_classes_by_offering(999)


@pytest.mark.parametrize("ids,titles", [
    (["1", "2"], ["One"]), (["1", "01"], ["One", "One"]),
    (["abc"], ["One"]), (["2147483648"], ["One"]),
])
def test_participation_rejects_invalid_pairs_before_opening_transaction(ids, titles):
    with patch("app.modules.courses.repository.transaction") as transaction:
        response = TestClient(app).post(
            "/api/v1/courses/lecturer-participations",
            json={"lecturer": "Lecturer", "course_id": ids, "course_name": titles},
        )
    assert response.status_code == 422
    transaction.assert_not_called()
