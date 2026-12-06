from pydantic import BaseModel

from app.modules.registration.schemas import ClassRequestResponse, RegistrationInput
from app.shared.types import BodyId, EnrollmentStatus


class CourseRequestLock(RegistrationInput):
    """Request to lock the student’s Selected course requests in one term."""

    term_id: BodyId


class CourseRequestLockResponse(BaseModel):
    """Term and request IDs changed by the phase-one lock operation."""

    term_id: int
    locked_count: int
    locked_request_ids: list[int]


class EnrollmentResponse(BaseModel):
    """Enrollment and current grades returned when a class request is confirmed."""

    id: int
    class_request_id: int
    status: EnrollmentStatus
    progress_score: float | None
    final_score: float | None
    letter_grade: str | None


class ClassRequestLockResponse(BaseModel):
    """Confirmed class request and its associated official enrollment."""

    class_request: ClassRequestResponse
    enrollment: EnrollmentResponse
