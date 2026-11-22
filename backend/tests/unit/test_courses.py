from unittest.mock import patch
import pytest

from app.modules.courses import service
from app.modules.courses.schemas import CourseCreate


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
    with pytest.raises(Exception):
        # credits must be between 0 and 5
        CourseCreate(
            course_code="IT9999",
            title="Overloaded Course",
            credits=10,
            department_id=1,
        )
