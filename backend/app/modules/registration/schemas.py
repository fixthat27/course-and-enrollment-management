from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.types import MAX_SQL_INT, QueryId, UtcDateTime


RequestStatus = Literal["Selected", "Locked", "Cancelled"]


class RegistrationInput(BaseModel):
    """Base model for student registration requests."""

    model_config = ConfigDict(extra="forbid")


class RegistrationFilterQuery(RegistrationInput):
    """Optional academic term and page bounds for the authenticated student."""

    term_id: QueryId | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=MAX_SQL_INT)


class RequestResponse(BaseModel):
    """Selection state and UTC timestamps shared by both registration phases."""

    id: int
    status: RequestStatus
    selected_at: UtcDateTime | None
    locked_at: UtcDateTime | None


class PageResponse(BaseModel):
    """Count and page bounds returned alongside registration list items."""

    total: int
    limit: int
    offset: int


class ErrorDetail(BaseModel):
    """Machine-readable registration failure, display message and structured context."""

    code: str
    message: str
    details: dict


class ErrorResponse(BaseModel):
    """HTTP error envelope used by student registration endpoints."""

    error: ErrorDetail


class ClassRequestResponse(RequestResponse):
    """Stored class selection linked to its parent course request."""

    course_request_id: int
    class_id: int
