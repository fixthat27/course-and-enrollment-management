from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.types import BodyId
from app.shared.schemas import PatchModel


OfferingStatus = Literal["Open", "Closed"]


class CourseOfferingBase(BaseModel):
    """Course and academic term fields accepted when opening an offering."""

    model_config = ConfigDict(extra="forbid")

    course_id: BodyId
    term_id: BodyId
    status: OfferingStatus = "Open"


class CourseOfferingCreate(CourseOfferingBase):
    """Request to open one course in an academic term."""


class CourseOfferingUpdate(PatchModel):
    """PATCH request to edit supplied course offering fields."""

    model_config = ConfigDict(extra="forbid")

    course_id: BodyId | None = None
    term_id: BodyId | None = None
    status: OfferingStatus | None = None


class CourseOfferingResponse(BaseModel):
    """Course offering returned by the catalog API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    term_id: int
    department_id: int
    academic_year: int
    semester: int
    is_current: bool
    course_code: str
    course_name: str
    description: str | None
    credits: int
    department_name: str
    course_status: str
    term: int
    status: str
    class_count: int = Field(ge=0)
