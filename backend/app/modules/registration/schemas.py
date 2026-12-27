from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.types import ListSort, MAX_SQL_INT, QueryId, UtcDateTime


RequestStatus = Literal["Selected", "Locked"]


SearchText = Annotated[str, Field(max_length=255)]


class RegistrationInput(BaseModel):
    """Base model for student registration requests."""

    model_config = ConfigDict(extra="forbid")


class PageQuery(RegistrationInput):
    """Page bounds shared by the authenticated student's lists."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=MAX_SQL_INT)


class RegistrationFilterQuery(PageQuery):
    """Optional term and literal course search for the authenticated student's requests."""

    sort: ListSort = "department"
    term_id: QueryId | None = None
    q: SearchText | None = Field(default=None, description="Part of the course code or title, or class code for class requests")
    term: SearchText | None = Field(default=None, description="Part of the term code, e.g. 20261")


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
