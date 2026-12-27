from pydantic import BaseModel

from app.modules.registration.schemas import (
    PageResponse,
    RegistrationInput,
    RequestResponse,
    RequestStatus,
)
from app.shared.types import BodyId, EnrollmentStatus, UtcDateTime


class CourseRequestCreate(RegistrationInput):
    """Request to select one course offering for the authenticated student."""

    offering_id: BodyId


class CourseRequestResponse(RequestResponse):
    """Stored course request returned after selection."""

    student_id: int
    offering_id: int


class CourseRequestListItem(BaseModel):
    """Course selection and progress through class selection and official enrollment."""

    course_request_id: int
    offering_id: int
    term_id: int
    course_code: str
    title: str
    credits: int
    status: RequestStatus
    selected_at: UtcDateTime | None
    locked_at: UtcDateTime | None
    course_request_status: RequestStatus
    course_locked_at: UtcDateTime | None
    class_request_id: int | None
    class_id: int | None
    class_code: str | None
    class_request_status: RequestStatus | None
    enrollment_id: int | None
    enrollment_status: EnrollmentStatus | None


class CourseRequestListResponse(PageResponse):
    """Page of course selections with the credit total of the requested term."""

    term_credits: int | None
    items: list[CourseRequestListItem]
