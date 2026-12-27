from datetime import time

from . import repository
from ..offerings import repository as offering_repository
from .schemas import CourseClassCreate, CourseClassUpdate, ManagedClassCreate, ManagedClassPatch
from app.modules.courses.repository import lecturer_by_id, lecturers_by_name
from app.modules.courses.utils import class_detail, weekday_number
from app.modules.courses.validations import (
    active_lecturer_id,
    require_active_lecturer,
    require_assignment,
    validate_class_enrollments,
    validate_schedule,
)
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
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


# HUST decision 80/QĐ-ĐHBK-ĐT. Each lesson lasts 45 minutes.
_SHIFTS = (
    ("06:45", "07:30", "08:25", "09:20", "10:15", "11:00"),
    ("12:30", "13:15", "14:10", "15:05", "16:00", "16:45"),
    ("17:45", "18:30"),
)


def _check_periods(start, end):
    if not (start.second or end.second or start.microsecond or end.microsecond):
        first = start.isoformat(timespec="minutes")
        hour, minute = divmod(end.hour * 60 + end.minute - 45, 60)
        last = f"{hour:02d}:{minute:02d}"
        if any(first in shift and last in shift and first <= last for shift in _SHIFTS):
            return
    raise CommandError("Choose HUST teaching periods within the same shift")


def _check_assignment(cursor, offering_id, lecturer_id, day, start, end, exclude_id=0):
    offering = offering_repository.lock_offering(cursor, offering_id)
    if offering is None:
        raise CommandError("Offering not found", "RESOURCE_NOT_FOUND", 404)
    require_active_lecturer(lecturer_by_id(cursor, lecturer_id))
    require_assignment(repository.assignment_exists(cursor, offering_id, lecturer_id))
    conflict = repository.teaching_conflict(cursor, lecturer_id, offering.term_id, day, start, end, exclude_id)
    if conflict:
        raise CommandError(f"Lecturer already teaches {conflict} at this time", "SCHEDULE_CONFLICT", 409)


def get_managed_class(class_id):
    return repository.get_course_class_by_id(class_id)


def create_course_class(class_data):
    values = validated_payload(CourseClassCreate, class_data)
    return class_detail(_create_class(values, legacy=True))


def create_managed_class(class_data):
    return _create_class(validated_payload(ManagedClassCreate, class_data))


@retry_deadlocks
def _create_class(values, *, legacy=False):
    with integrity_errors("Class code already exists"), transaction_cursor() as cursor:
        if legacy:
            values = _class_values(cursor, values)
        start, end = time.fromisoformat(values["start_time"]), time.fromisoformat(values["end_time"])
        validate_schedule(start, end)
        _check_periods(start, end)
        _check_assignment(cursor, values["offering_id"], values["lecturer_id"], values["day_of_week"], start, end)
        class_id = repository.insert_class(cursor, values)
        return repository.read_class(cursor, class_id)


def update_course_class(class_id: int, changes: dict) -> dict | None:
    values = validated_payload(CourseClassUpdate, changes, patch=True)
    record = _update_class(class_id, values, legacy=True)
    return class_detail(record) if record else None


def update_managed_class(class_id, changes):
    return _update_class(class_id, validated_payload(ManagedClassPatch, changes, patch=True))


def assign_lecturer(class_id, lecturer_id):
    return _update_class(class_id, {"lecturer_id": lecturer_id})


@retry_deadlocks
def _update_class(class_id, changes, *, legacy=False):
    """All assignment, schedule and capacity edits validate against the same locked class."""
    with integrity_errors("Class code already exists"), transaction_cursor() as cursor:
        current = repository.lock_class(cursor, class_id)
        if current is None:
            return None
        values = _class_values(cursor, changes) if legacy else changes
        offering_id = values.get("offering_id", current.offering_id)
        lecturer_id = values.get("lecturer_id", current.lecturer_id)
        if offering_id != current.offering_id and repository.class_has_requests(cursor, class_id):
            raise CommandError("Cannot move a class that has student requests", "RESOURCE_IN_USE", 409)
        start = time.fromisoformat(values["start_time"]) if "start_time" in values else current.start_time
        end = time.fromisoformat(values["end_time"]) if "end_time" in values else current.end_time
        validate_schedule(start, end)
        schedule_changed = (start, end, values.get("day_of_week", current.day_of_week)) != (
            current.start_time, current.end_time, current.day_of_week,
        )
        if (schedule_changed or values.get("capacity", current.capacity) < current.capacity
                or lecturer_id != current.lecturer_id):
            occupied = repository.count_enrollments(cursor, class_id)
            validate_class_enrollments(current, values, lecturer_id, occupied)
            if occupied and schedule_changed:
                raise CommandError("Cannot reschedule a class with enrollments", "RESOURCE_IN_USE", 409)
        # Preserve legacy times on unrelated edits and lecturer reassignment.
        if schedule_changed:
            _check_periods(start, end)
        if schedule_changed or offering_id != current.offering_id or lecturer_id != current.lecturer_id:
            _check_assignment(cursor, offering_id, lecturer_id, values.get("day_of_week", current.day_of_week),
                              start, end, class_id)
        if values != {"lecturer_id": current.lecturer_id}:
            repository.patch_class(cursor, class_id, values)
        return repository.read_class(cursor, class_id)


def delete_course_class(class_id: int) -> bool:
    """Delete an unreferenced class, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_course_class(class_id)


def list_page(limit, offset, q=None, archive=None, is_current=None, sort="department"):
    return repository.list_page(limit, offset, q, archive, is_current, sort)
