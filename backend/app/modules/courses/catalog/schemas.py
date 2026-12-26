from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.shared.types import BodyId
from app.shared.schemas import CourseCode, CourseStatus, PatchModel, Title


Description = Annotated[str, Field(max_length=500)]
Credits = Annotated[int, Field(strict=True, ge=0, le=5)]


class CourseBase(BaseModel):
    """Catalog fields supplied when creating a course."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    course_code: CourseCode
    title: Title
    department_id: BodyId
    description: Description | None = None
    credits: Credits
    status: CourseStatus = "Active"


class CourseCreate(CourseBase):
    """Request to create a course catalog entry."""


class CourseUpdate(PatchModel):
    """Request to update selected fields of a catalog entry."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nullable_fields = frozenset({"description"})

    course_code: CourseCode | None = None
    title: Title | None = None
    department_id: BodyId | None = None
    description: Description | None = None
    credits: Credits | None = None
    status: CourseStatus | None = None


class CourseResponse(BaseModel):
    """Catalog detail or list item including the department display name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    title: str
    department_id: int
    department_name: str
    description: str | None = None
    credits: int
    status: str


class ManagerCourseCreate(CourseCreate):
    """Manager input uses the singular credit field specified in section 6.4."""

    credits: int = Field(alias="credit", strict=True, ge=1, le=5)


class ManagerCourseUpdate(CourseUpdate):
    """Manager edits preserve the distinction between null and omitted fields."""

    credits: int | None = Field(None, alias="credit", strict=True, ge=1, le=5)


class ManagerCourseResponse(CourseResponse):
    """Manager catalog item with the HTTP credit field."""

    credits: int = Field(serialization_alias="credit")
