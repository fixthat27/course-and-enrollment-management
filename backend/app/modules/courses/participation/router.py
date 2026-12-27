from fastapi import status

from . import service
from .schemas import (
    CourseLecturer, LecturerCourseParticipationCreate, LecturerCourseParticipationResponse,
    LecturerSelection, ParticipationResponse,
)
from app.shared.types import ListSort
from app.shared.http import MANAGER, Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("/courses/lecturer-participations", "Lecturer Participations")


@router.get("/{participation_id}", response_model=LecturerCourseParticipationResponse)
def get_lecturer_course_participation(participation_id: RecordId):
    """Read one lecturer-course participation by ID."""
    return require_found(service.get_lecturer_course_participation(participation_id), "Lecturer-course participation")


@router.post(
    "", dependencies=[MANAGER],
    response_model=LecturerCourseParticipationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lecturer_course_participation(payload: LecturerCourseParticipationCreate):
    """Add all listed courses atomically. The returned ID belongs to the first pair."""
    return service.create_lecturer_course_participation(payload)


@router.patch("/{participation_id}", dependencies=[MANAGER], response_model=LecturerCourseParticipationResponse)
def update_lecturer_course_participation(participation_id: RecordId, payload: LecturerCourseParticipationCreate):
    """Update the lecturer-course participation identified by the path."""
    record = service.update_lecturer_course_participation(
        participation_id, payload.model_dump(exclude_unset=True),
    )
    return require_found(record, "Lecturer-course participation")


@router.delete("/{participation_id}", dependencies=[MANAGER], status_code=status.HTTP_204_NO_CONTENT)
def delete_lecturer_course_participation(participation_id: RecordId):
    """Delete the lecturer-course participation when no dependent record uses it."""
    require_found(service.delete_lecturer_course_participation(participation_id), "Lecturer-course participation")


manager_router = catalog_router("/manager/courses/{course_id}/lecturers", "Lecturer Participations", manager=True)


@manager_router.get("", response_model=Page[CourseLecturer])
def course_lecturers(course_id: RecordId, page: Paging, sort: ListSort = "department"):
    return require_found(service.list_for_course(course_id, *page, sort), "Course")


@manager_router.post("", response_model=ParticipationResponse, status_code=201)
def add_lecturer(course_id: RecordId, payload: LecturerSelection):
    return service.add_lecturer(course_id, payload.lecturer_id)


@manager_router.delete("/{lecturer_id}", status_code=204)
def remove_lecturer(course_id: RecordId, lecturer_id: RecordId):
    require_found(service.remove_lecturer(course_id, lecturer_id), "Participation")
