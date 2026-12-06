from ..offerings import repository as offering_repository
from ..shared.service import integrity_errors, validated_payload
from . import repository
from .schemas import CourseClassCreate, CourseClassUpdate


def list_classes_by_offering(offering_id: int) -> list[dict]:
    """Read the weekly class schedule; a known offering may have no classes."""
    if offering_repository.get_course_offering_by_id(offering_id) is None:
        raise ValueError("Course offering not found")
    return repository.get_classes_by_offering_id(offering_id)


def get_course_class(class_id: int) -> dict | None:
    """Find one scheduled class and its assigned lecturer."""
    return repository.get_course_class_by_id(class_id)


def create_course_class(class_data) -> dict:
    """Create a scheduled class with an eligible lecturer."""
    with integrity_errors("Class code already exists"):
        return repository.create_course_class(validated_payload(CourseClassCreate, class_data))


def update_course_class(class_id: int, changes: dict) -> dict | None:
    """Patch a class subject to its existing requests, enrollments and assignment."""
    with integrity_errors("Class code already exists"):
        return repository.update_course_class(class_id, validated_payload(CourseClassUpdate, changes, patch=True))


def delete_course_class(class_id: int) -> bool:
    """Delete an unreferenced class, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_class(class_id)
