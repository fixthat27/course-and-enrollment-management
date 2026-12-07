from typing import Annotated

from fastapi import APIRouter, Query, status

from . import service
from .schemas import CourseOfferingCreate, CourseOfferingResponse, CourseOfferingUpdate
from app.shared.http import command_errors, require_found


router = APIRouter(prefix="/courses/offerings", tags=["Course Offerings"])


@router.get("", response_model=list[CourseOfferingResponse])
def get_offerings(
    course_code: Annotated[str | None, Query(max_length=255)] = None,
    course_title: Annotated[str | None, Query(max_length=255)] = None,
    department_name: Annotated[str | None, Query(max_length=255)] = None,
    term: Annotated[str | None, Query(max_length=255, description="Part of the term code, e.g. 20261")] = None,
):
    """Search offering details by course, department and term, including closed offerings."""
    return service.get_offerings(course_code, course_title, department_name, term)


@router.get("/{course_offering_id}", response_model=CourseOfferingResponse)
def get_course_offering(course_offering_id: int):
    """Read one course offering by ID."""
    return require_found(service.get_course_offering(course_offering_id), "Course offering")


@router.post("", response_model=CourseOfferingResponse, status_code=status.HTTP_201_CREATED)
def create_course_offering(payload: CourseOfferingCreate):
    """Create a course offering and return the persisted record."""
    with command_errors(status.HTTP_409_CONFLICT):
        return service.create_course_offering(payload)


@router.patch("/{course_offering_id}", response_model=CourseOfferingResponse)
def update_course_offering(course_offering_id: int, payload: CourseOfferingUpdate):
    """Update the course offering identified by the path."""
    with command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course_offering(course_offering_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course offering")


@router.delete("/{course_offering_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_offering(course_offering_id: int):
    """Delete the course offering when no dependent record uses it."""
    with command_errors(status.HTTP_409_CONFLICT):
        require_found(service.delete_course_offering(course_offering_id), "Course offering")
