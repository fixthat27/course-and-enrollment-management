from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.modules.registration.schemas import PageQuery, PageResponse, SearchText
from app.shared.types import ListSort, EnrollmentStatus, QueryId, UtcDateTime


LetterGrade = Literal["A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"]


Score = Annotated[Decimal, Field(ge=0, le=10, decimal_places=2)]


class HistoryFilterQuery(PageQuery):
    """Literal text and exact grade filters for the authenticated student's previous terms."""

    sort: ListSort = "department"
    term_id: QueryId | None = None
    term: SearchText | None = Field(default=None, description="Part of the term code, e.g. 20252")
    course_code: SearchText | None = None
    course_title: SearchText | None = None
    progress_score: Score | None = None
    final_score: Score | None = None
    letter_grade: LetterGrade | None = None


class HistoryItem(BaseModel):
    """Official enrollment and grades from a previous term."""

    enrollment_id: int
    class_request_id: int
    term_id: int
    academic_year: int
    semester: int
    course_code: str
    title: str
    credit: int
    class_code: str
    status: EnrollmentStatus
    progress_score: float | None
    final_score: float | None
    letter_grade: LetterGrade | None
    registered_at: UtcDateTime


class HistoryResponse(PageResponse):
    """Page of the authenticated student's academic history."""

    items: list[HistoryItem]
