from . import repository
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from .schemas import CourseCreate, CourseUpdate
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def list_courses(
    course_code: str | None = None,
    course_title: str | None = None,
    department_name: str | None = None,
    *, active_only=False, q=None, department_id=None, sort="department",
) -> list[dict]:
    """Find courses by text or department, including courses with no classes."""
    return repository.get_all_courses(
        course_code, course_title, department_name,
        active_only=active_only, q=q, department_id=department_id, sort=sort,
    )


def get_course(course_id: int) -> dict | None:
    """Return a catalog entry by ID, or None when absent."""
    return repository.get_course_by_id(course_id)


def create_course(course_data) -> dict:
    """Create a course with a unique code and return the persisted catalog entry."""
    values = validated_payload(CourseCreate, course_data)
    _check_weights(values)
    code = values["course_code"]
    if repository.get_course_by_code(code):
        raise CommandError(f"Course code '{code}' already exists", "DUPLICATE_RESOURCE", 409)
    with integrity_errors(f"Course code '{code}' already exists"):
        return repository.create_course(values)


def _check_weights(values):
    if values["progress_weight"] + values["final_weight"] != 1:
        raise CommandError("Course weights must add up to 1.00")


@retry_deadlocks
def update_course(course_id: int, changes: dict) -> dict | None:
    """Update only supplied fields; description may be explicitly cleared."""
    values = validated_payload(CourseUpdate, changes, patch=True)
    if "course_code" in values:
        if repository.get_course_by_id(course_id) is None:
            return None
        other = repository.get_course_by_code(values["course_code"])
        if other and other["id"] != course_id:
            raise CommandError(f"Course code '{values['course_code']}' already exists", "DUPLICATE_RESOURCE", 409)
    with integrity_errors("Course code already exists"), transaction_cursor() as cursor:
        current = repository.lock_course(cursor, course_id)
        if current is None:
            return None
        for key in ("progress_weight", "final_weight"):
            if key in values and values.pop(key) != current[key]:
                raise CommandError("Course weights are fixed at creation", "RESOURCE_IN_USE", 409)
        return repository.update_course(cursor, course_id, values) if values else current


def delete_course(course_id: int) -> bool:
    """Delete an unreferenced course, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course(course_id)


def list_page(limit, offset, q=None, inactive_only=None, sort="department"):
    return repository.list_page(limit, offset, q, inactive_only, sort)


def eligible_lecturers(course_id, user, limit, offset, sort="department"):
    course = get_course(course_id)
    if not course or (course["status"] != "Active" and user["role"].casefold() != "manager"):
        return None
    return repository.eligible_lecturers(course_id, limit, offset, sort)
