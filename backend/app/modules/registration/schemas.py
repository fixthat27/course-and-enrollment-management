"""Registration API contracts."""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


MAX_SQL_INT = 2_147_483_647
QueryId = Annotated[int, Field(gt=0, le=MAX_SQL_INT)]
BodyId = Annotated[int, Field(strict=True, gt=0, le=MAX_SQL_INT)]
RequestStatus = Literal["Selected", "Locked", "Cancelled"]
EnrollmentStatus = Literal["Verified", "Studying", "Completed", "Dropped"]


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


UtcDateTime = Annotated[datetime, AfterValidator(_as_utc)]


class RegistrationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CourseRequestCreate(RegistrationInput):
    offering_id: BodyId


class CourseRequestLock(RegistrationInput):
    term_id: BodyId


class ClassRequestCreate(RegistrationInput):
    course_request_id: BodyId
    class_id: BodyId


class ClassRequestUpdate(RegistrationInput):
    class_id: BodyId


class RegistrationFilterQuery(RegistrationInput):
    term_id: QueryId | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=MAX_SQL_INT)


class RequestResponse(BaseModel):
    id: int
    status: RequestStatus
    selected_at: UtcDateTime | None
    locked_at: UtcDateTime | None


class CourseRequestResponse(RequestResponse):
    student_id: int
    offering_id: int


class CourseRequestListItem(BaseModel):
    course_request_id: int
    offering_id: int
    course_code: str
    title: str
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


class PageResponse(BaseModel):
    total: int
    limit: int
    offset: int


class CourseRequestListResponse(PageResponse):
    items: list[CourseRequestListItem]


class CourseRequestLockResponse(BaseModel):
    term_id: int
    locked_count: int
    locked_request_ids: list[int]


class ClassRequestResponse(RequestResponse):
    course_request_id: int
    class_id: int


class ClassRequestListItem(ClassRequestResponse):
    term_id: int
    class_code: str


class ClassRequestListResponse(PageResponse):
    items: list[ClassRequestListItem]


class EnrollmentResponse(BaseModel):
    id: int
    class_request_id: int
    status: EnrollmentStatus
    progress_score: float | None
    final_score: float | None
    letter_grade: str | None


class ClassRequestLockResponse(BaseModel):
    class_request: ClassRequestResponse
    enrollment: EnrollmentResponse


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict


class ErrorResponse(BaseModel):
    error: ErrorDetail
