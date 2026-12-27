from . import repository
from .schemas import LecturerCourseParticipationCreate
from app.modules.courses.catalog import repository as catalog
from app.modules.courses.repository import lecturer_by_id, lecturers_by_name
from app.modules.courses.utils import participation_detail
from app.modules.courses.validations import active_lecturer_id, require_active_lecturer, require_unused_participation
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def get_lecturer_course_participation(participation_id: int) -> dict | None:
    """Find the lecturer and course linked by a participation ID."""
    record = repository.get_lecturer_course_participation_by_id(participation_id)
    return participation_detail(record) if record else None


def _course_ids(cursor, data: dict) -> list[int]:
    """Resolve each submitted ID/title pair against the catalog in request order."""
    course_ids = []
    for raw_id, title in zip(data["course_id"], data["course_name"], strict=True):
        course_id = int(raw_id)
        record = repository.get_course_title(cursor, course_id)
        if record is None or record.title != title:
            raise CommandError("Course ID and name do not match the catalog")
        course_ids.append(course_id)
    return course_ids


@retry_deadlocks
def create_lecturer_course_participation(participation_data) -> dict:
    values = validated_payload(LecturerCourseParticipationCreate, participation_data)
    with integrity_errors("Lecturer already participates in this course", code="PARTICIPATION_EXISTS"), transaction_cursor() as cursor:
        lecturer_id = active_lecturer_id(lecturers_by_name(cursor, values["lecturer"]))
        course_ids = _course_ids(cursor, values)
        inserted = [repository.insert_participation(cursor, lecturer_id, course_id) for course_id in course_ids]
        first = repository.read_participation(cursor, inserted[0])
        return {"id": first["id"], "lecturer": first["lecturer"],
                "course_id": [str(course_id) for course_id in course_ids], "course_name": values["course_name"]}


@retry_deadlocks
def update_lecturer_course_participation(participation_id: int, changes: dict) -> dict | None:
    values = validated_payload(LecturerCourseParticipationCreate, changes)
    if len(values["course_id"]) != 1:
        raise CommandError("A participation update must identify exactly one course")
    with integrity_errors("Lecturer already participates in this course", code="PARTICIPATION_EXISTS"), transaction_cursor() as cursor:
        current = repository.lock_participation(cursor, participation_id)
        if current is None:
            return None
        lecturer_id = active_lecturer_id(lecturers_by_name(cursor, values["lecturer"]))
        course_id = _course_ids(cursor, values)[0]
        if (lecturer_id, course_id) != (current.lecturer_id, current.course_id):
            require_unused_participation(repository.has_assigned_class(cursor, current.lecturer_id, current.course_id))
            repository.patch_participation(cursor, lecturer_id, course_id, participation_id)
        return participation_detail(repository.read_participation(cursor, participation_id))


@retry_deadlocks
def delete_lecturer_course_participation(participation_id: int) -> bool:
    with integrity_errors(deleting=True), transaction_cursor() as cursor:
        current = repository.lock_participation(cursor, participation_id)
        if current is None:
            return False
        require_unused_participation(repository.has_assigned_class(cursor, current.lecturer_id, current.course_id))
        repository.delete_participation(cursor, participation_id)
        return True


def list_for_course(course_id, limit, offset, sort="department"):
    if catalog.get_course_by_id(course_id) is None:
        return None
    return repository.course_lecturers(course_id, limit, offset, sort)


@retry_deadlocks
def add_lecturer(course_id, lecturer_id):
    with integrity_errors("Participation already exists", code="PARTICIPATION_EXISTS"), transaction_cursor() as cursor:
        if repository.get_course_title(cursor, course_id) is None:
            raise CommandError("Course not found", "RESOURCE_NOT_FOUND", 404)
        require_active_lecturer(lecturer_by_id(cursor, lecturer_id))
        pair_id = repository.insert_participation(cursor, lecturer_id, course_id)
        return {"id": pair_id, "course_id": course_id, "lecturer_id": lecturer_id}


@retry_deadlocks
def remove_lecturer(course_id, lecturer_id):
    with transaction_cursor() as cursor:
        pair_id = repository.lock_pair(cursor, course_id, lecturer_id)
        if pair_id is None:
            return False
        require_unused_participation(repository.has_assigned_class(cursor, lecturer_id, course_id))
        repository.delete_participation(cursor, pair_id)
        return True
