from typing import Annotated

from fastapi import APIRouter, Query, status

from . import service
from .schemas import CourseCreate, CourseResponse, CourseUpdate
from app.shared.http import command_errors, require_found


router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("", response_model=list[CourseResponse])
def get_courses(
    course_code: Annotated[str | None, Query(max_length=255, description="Course code")] = None,
    course_title: Annotated[str | None, Query(max_length=255, description="Course title")] = None,
    department_name: Annotated[str | None, Query(max_length=255, description="Department name")] = None,
    lecturer_name: Annotated[str | None, Query(max_length=255, description="Exact lecturer's name")] = None,
):
    """List courses by text, department or lecturer participation, across all terms."""
    return service.list_courses(course_code, course_title, department_name, lecturer_name)


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(course_id: int):
    """Read one course catalog entry by ID."""
    return require_found(service.get_course(course_id), "Course")


@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate):
    """Create a course catalog entry and return the persisted record."""
    with command_errors(status.HTTP_409_CONFLICT):
        return service.create_course(payload)


@router.patch("/{course_id}", response_model=CourseResponse)
def update_course(course_id: int, payload: CourseUpdate):
    """Update the course catalog entry identified by the path."""
    with command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course(course_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course")


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int):
    """Delete the course catalog entry when no dependent record uses it."""
    with command_errors(status.HTTP_409_CONFLICT):
        require_found(service.delete_course(course_id), "Course")
