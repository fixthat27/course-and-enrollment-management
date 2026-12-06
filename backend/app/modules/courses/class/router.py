from fastapi import APIRouter, status

from . import service
from .schemas import CourseClassCreate, CourseClassResponse, CourseClassUpdate
from app.shared.http import command_errors, require_found


router = APIRouter(prefix="/courses/classes", tags=["Course Classes"])


@router.get("/{class_id}", response_model=CourseClassResponse)
def get_course_class(class_id: int):
    """Read one scheduled course class by ID."""
    return require_found(service.get_course_class(class_id), "Course class")


@router.post("", response_model=CourseClassResponse, status_code=status.HTTP_201_CREATED)
def create_course_class(payload: CourseClassCreate):
    """Create a scheduled course class and return the persisted record."""
    with command_errors(status.HTTP_409_CONFLICT):
        return service.create_course_class(payload)


@router.patch("/{class_id}", response_model=CourseClassResponse)
def update_course_class(class_id: int, payload: CourseClassUpdate):
    """Update the scheduled course class identified by the path."""
    with command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course_class(class_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course class")


@router.delete("/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_class(class_id: int):
    """Delete the scheduled course class when no dependent record uses it."""
    with command_errors(status.HTTP_409_CONFLICT):
        require_found(service.delete_course_class(class_id), "Course class")
