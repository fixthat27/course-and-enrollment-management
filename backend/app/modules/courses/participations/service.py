from ..shared.service import integrity_errors, validated_payload
from . import repository
from .schemas import LecturerCourseParticipationCreate


def get_lecturer_course_participation(participation_id: int) -> dict | None:
    """Find the lecturer and course linked by a participation ID."""
    return repository.get_lecturer_course_participation_by_id(participation_id)


def create_lecturer_course_participation(participation_data) -> dict:
    """Register all requested courses atomically, returning the first pair's ID."""
    values = validated_payload(LecturerCourseParticipationCreate, participation_data)
    with integrity_errors("Lecturer already participates in this course"):
        return repository.create_lecturer_course_participation(values)


def update_lecturer_course_participation(participation_id: int, changes: dict) -> dict | None:
    """Replace the lecturer-course pair only while the old pair is unused."""
    values = validated_payload(LecturerCourseParticipationCreate, changes)
    with integrity_errors("Lecturer already participates in this course"):
        return repository.update_lecturer_course_participation(participation_id, values)


def delete_lecturer_course_participation(participation_id: int) -> bool:
    """Remove an unused relationship, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_lecturer_course_participation(participation_id)
