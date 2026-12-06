from . import repository
from .schemas import CourseOfferingCreate, CourseOfferingUpdate
from app.modules.courses.validations import require_active_course
from app.shared.database.transaction import transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def list_course_offerings() -> list[dict]:
    """List course offerings across terms, including closed offerings."""
    return repository.get_all_course_offerings()


def list_offerings_by_term(term_id: int, course_id: int | None = None) -> list[dict]:
    """Read a term's offerings and class counts, optionally for a single course."""
    return repository.get_offerings_by_term(term_id, course_id)


def get_course_offering(course_offering_id: int) -> dict | None:
    """Find an offering by its ID."""
    return repository.get_course_offering_by_id(course_offering_id)


def create_course_offering(course_offering_data) -> dict:
    values = validated_payload(CourseOfferingCreate, course_offering_data)
    with integrity_errors("Course already has an offering in this term"), transaction_cursor() as cursor:
        require_active_course(repository.get_course_status(cursor, values["course_id"]))
        return repository.insert_offering(cursor, values)


def update_course_offering(course_offering_id: int, changes: dict) -> dict | None:
    values = validated_payload(CourseOfferingUpdate, changes, patch=True)
    with integrity_errors("Course already has an offering in this term"), transaction_cursor() as cursor:
        current = repository.lock_offering(cursor, course_offering_id)
        if current is None:
            return None
        if (values.get("course_id", current.course_id) != current.course_id
                or values.get("term_id", current.term_id) != current.term_id):
            if repository.has_dependents(cursor, course_offering_id):
                raise CommandError("Cannot change the course or term of an offering in use")
        return repository.patch_offering(cursor, course_offering_id, values)


def delete_course_offering(course_offering_id: int) -> bool:
    """Delete an unused offering, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_offering(course_offering_id)
