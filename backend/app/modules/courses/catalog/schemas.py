from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.shared.schemas import CourseCode, CourseStatus, PatchModel, Title


Description = Annotated[str, Field(max_length=500)]
Credits = Annotated[int, Field(ge=0, le=5)]


class CourseBase(BaseModel):
    """Catalog fields supplied when creating a course."""

    course_code: CourseCode
    title: Title
    department_name: str
    description: Description | None = None
    credits: Credits
    status: CourseStatus = "Active"


class CourseCreate(CourseBase):
    """Request to create a course catalog entry."""


class CourseUpdate(PatchModel):
    """Request to update selected fields of a catalog entry."""

    nullable_fields = frozenset({"description"})

    course_code: CourseCode | None = None
    title: Title | None = None
    department_name: str | None = None
    description: Description | None = None
    credits: Credits | None = None
    status: CourseStatus | None = None


class CourseResponse(BaseModel):
    """Catalog detail or list item including the department display name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    title: str
    department_name: str
    description: str | None = None
    credits: int
    status: str
