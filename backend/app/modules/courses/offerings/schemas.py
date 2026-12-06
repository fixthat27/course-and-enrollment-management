from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.shared.schemas import PatchModel


OfferingStatus = Literal["Open", "Closed"]

class CourseOfferingBase(BaseModel):
    """Course and academic term fields accepted when opening an offering."""

    course_code: str
    course_name: str
    term: int
    status: OfferingStatus = "Open"


class CourseOfferingCreate(CourseOfferingBase):
    """Request to open one course in an academic term."""


class CourseOfferingUpdate(PatchModel):
    """PATCH request to edit supplied course offering fields."""

    course_code: str | None = None
    course_name: str | None = None
    term: int | None = None
    status: OfferingStatus | None = None


class CourseOfferingResponse(BaseModel):
    """Course offering returned by the catalog API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    course_name: str
    term: int
    status: str
