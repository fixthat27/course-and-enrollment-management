from datetime import time

from . import repository
from ..offerings import repository as offering_repository
from .schemas import CourseClassCreate, CourseClassUpdate
from app.modules.courses.repository import lecturers_by_name
from app.modules.courses.utils import class_detail, weekday_number
from app.modules.courses.validations import (
    active_lecturer_id,
    require_assignment,
    validate_class_enrollments,
    validate_schedule,
)
from app.shared.database.transaction import transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def list_classes_by_offering(offering_id: int) -> list[dict]:
    """Read the weekly class schedule; a known offering may have no classes."""
    if offering_repository.get_course_offering_by_id(offering_id) is None:
        raise CommandError("Course offering not found")
    return repository.get_classes_by_offering_id(offering_id)


def get_course_class(class_id: int) -> dict | None:
    """Find one scheduled class and its assigned lecturer."""
    record = repository.get_course_class_by_id(class_id)
    return class_detail(record) if record else None


def _class_values(cursor, data: dict) -> dict:
    """Map supplied API fields to the SQL columns; preserve omitted PATCH fields."""
    values = dict(data)
    if "course_offering_id" in values:
        values["offering_id"] = values.pop("course_offering_id")
    if "lecturer" in values:
        values["lecturer_id"] = active_lecturer_id(lecturers_by_name(cursor, values.pop("lecturer")))
    if "day_of_week" in values:
        values["day_of_week"] = weekday_number(values["day_of_week"])
    if "status" in values:
        values["status"] = {"Active": "Open", "Inactive": "Closed"}[values["status"]]
    return values


def create_course_class(class_data) -> dict:
    values = validated_payload(CourseClassCreate, class_data)
    with integrity_errors("Class code already exists"), transaction_cursor() as cursor:
        values = _class_values(cursor, values)
        require_assignment(repository.assignment_exists(cursor, values["offering_id"], values["lecturer_id"]))
        class_id = repository.insert_class(cursor, values)
        return class_detail(repository.read_class(cursor, class_id))


def update_course_class(class_id: int, changes: dict) -> dict | None:
    values = validated_payload(CourseClassUpdate, changes, patch=True)
    with integrity_errors("Class code already exists"), transaction_cursor() as cursor:
        current = repository.lock_class(cursor, class_id)
        if current is None:
            return None
        values = _class_values(cursor, values)
        offering_id = values.get("offering_id", current.offering_id)
        lecturer_id = values.get("lecturer_id", current.lecturer_id)
        if offering_id != current.offering_id and repository.class_has_requests(cursor, class_id):
            raise CommandError("Cannot move a class that has student requests")
        start = time.fromisoformat(values["start_time"]) if "start_time" in values else current.start_time
        end = time.fromisoformat(values["end_time"]) if "end_time" in values else current.end_time
        validate_schedule(start, end)
        if offering_id != current.offering_id or lecturer_id != current.lecturer_id:
            require_assignment(repository.assignment_exists(cursor, offering_id, lecturer_id))
        if values.get("capacity", current.capacity) < current.capacity or lecturer_id != current.lecturer_id:
            validate_class_enrollments(current, values, lecturer_id, repository.count_enrollments(cursor, class_id))
        repository.patch_class(cursor, class_id, values)
        return class_detail(repository.read_class(cursor, class_id))


def delete_course_class(class_id: int) -> bool:
    """Delete an unreferenced class, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_class(class_id)
