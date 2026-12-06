from fastapi import APIRouter, status

from . import service
from .schemas import LecturerCourseParticipationCreate, LecturerCourseParticipationResponse
from app.shared.http import command_errors, require_found


router = APIRouter(prefix="/courses/lecturer-participations", tags=["Lecturer Participations"])


@router.get("/{participation_id}", response_model=LecturerCourseParticipationResponse)
def get_lecturer_course_participation(participation_id: int):
    """Read one lecturer-course participation by ID."""
    return require_found(service.get_lecturer_course_participation(participation_id), "Lecturer-course participation")


@router.post(
    "",
    response_model=LecturerCourseParticipationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lecturer_course_participation(payload: LecturerCourseParticipationCreate):
    """Add all listed courses atomically. The returned ID belongs to the first pair."""
    with command_errors(status.HTTP_409_CONFLICT):
        return service.create_lecturer_course_participation(payload)


@router.patch("/{participation_id}", response_model=LecturerCourseParticipationResponse)
def update_lecturer_course_participation(participation_id: int, payload: LecturerCourseParticipationCreate):
    """Update the lecturer-course participation identified by the path."""
    with command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_lecturer_course_participation(
            participation_id, payload.model_dump(exclude_unset=True),
        )
    return require_found(record, "Lecturer-course participation")


@router.delete("/{participation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecturer_course_participation(participation_id: int):
    """Delete the lecturer-course participation when no dependent record uses it."""
    with command_errors(status.HTTP_409_CONFLICT):
        require_found(service.delete_lecturer_course_participation(participation_id), "Lecturer-course participation")
