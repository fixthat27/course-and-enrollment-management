from ..shared.service import integrity_errors, validated_payload
from . import repository
from .schemas import CourseOfferingCreate, CourseOfferingUpdate

# ==============================
# List course offerings
# ==============================
def list_course_offerings() -> list[dict]:
    """List course offerings across terms, including closed offerings."""
    return repository.get_all_course_offerings()


def list_offerings_by_term(term_id: int, course_id: int | None = None) -> list[dict]:
    """Read a term's offerings and class counts, optionally for a single course."""
    return repository.get_offerings_by_term(term_id, course_id)

# ========================================
# CRUD operations for a course offering
# ========================================
def get_course_offering(course_offering_id: int) -> dict | None:
    """Find an offering by its ID."""
    return repository.get_course_offering_by_id(course_offering_id)


def create_course_offering(course_offering_data) -> dict:
    """Open an active course in a term once."""
    with integrity_errors("Course already has an offering in this term"):
        return repository.create_course_offering(validated_payload(CourseOfferingCreate, course_offering_data))


def update_course_offering(course_offering_id: int, changes: dict) -> dict | None:
    """Patch an offering while preserving course and term links used by dependents."""
    values = validated_payload(CourseOfferingUpdate, changes, patch=True)
    with integrity_errors("Course already has an offering in this term"):
        return repository.update_course_offering(course_offering_id, values)


def delete_course_offering(course_offering_id: int) -> bool:
    """Delete an unused offering, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_offering(course_offering_id)
