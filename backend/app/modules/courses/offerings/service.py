from . import repository
from .schemas import CourseOfferingCreate, CourseOfferingUpdate
from app.modules.courses.validations import require_active_course
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def get_offerings(
    course_code: str | None = None,
    course_title: str | None = None,
    department_name: str | None = None,
    term: str | None = None,
    *, open_only=False, student_id=None, sort="department",
) -> list[dict]:
    """List offering details across terms, optionally filtered by catalog fields and term code."""
    return repository.get_offerings(course_code, course_title, department_name, term, open_only=open_only,
                                    student_id=student_id, sort=sort)


def list_offerings_by_term(term_id: int, course_id: int | None = None) -> list[dict]:
    """Read a term's offerings and class counts, optionally for a single course."""
    return repository.get_offerings_by_term(term_id, course_id=course_id)


def get_course_offering(course_offering_id: int) -> dict | None:
    """Find an offering by its ID."""
    return repository.get_course_offering_by_id(course_offering_id)


def create_course_offering(course_offering_data) -> dict:
    values = validated_payload(CourseOfferingCreate, course_offering_data)
    with integrity_errors("Course already has an offering in this term"), transaction_cursor() as cursor:
        require_active_course(repository.get_course_status(cursor, values["course_id"]))
        return repository.insert_offering(cursor, values)


@retry_deadlocks
def update_course_offering(course_offering_id: int, changes: dict) -> dict | None:
    values = validated_payload(CourseOfferingUpdate, changes, patch=True)
    with integrity_errors("Course already has an offering in this term"), transaction_cursor() as cursor:
        current = repository.lock_offering(cursor, course_offering_id)
        if current is None:
            return None
        if (values.get("course_id", current.course_id) != current.course_id
                or values.get("term_id", current.term_id) != current.term_id):
            if repository.has_dependents(cursor, course_offering_id):
                raise CommandError("Cannot change the course or term of an offering in use", "RESOURCE_IN_USE", 409)
            require_active_course(repository.get_course_status(cursor, values.get("course_id", current.course_id)))
        return repository.patch_offering(cursor, course_offering_id, values)


def delete_course_offering(course_offering_id: int) -> bool:
    """Delete an unused offering, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_offering(course_offering_id)


def list_page(limit, offset, q=None, archive=None, is_current=None, sort="department"):
    return repository.list_page(limit, offset, q, archive, is_current, sort)
