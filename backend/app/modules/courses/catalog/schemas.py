from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.shared.types import BodyId
from app.shared.schemas import CourseCode, CourseStatus, PatchModel, Title


Weight = Annotated[Decimal, Field(ge=0, le=1, max_digits=3, decimal_places=2)]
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
    progress_weight: Weight = Decimal("0.50")
    final_weight: Weight = Decimal("0.50")
    status: Literal["Active"] = "Active"

    @model_validator(mode="after")
    def paired_weights(self):
        if ("progress_weight" in self.model_fields_set) != ("final_weight" in self.model_fields_set):
            raise ValueError("Supply both weights or leave both blank")
        return self


class CourseCreate(CourseBase):
    """Request to create a course catalog entry."""


class CourseUpdate(PatchModel):
    """Update catalog fields. Supplied weights must equal the original values."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nullable_fields = frozenset({"description"})

    course_code: CourseCode | None = None
    title: Title | None = None
    department_id: BodyId | None = None
    description: Description | None = None
    credits: Credits | None = None
    progress_weight: Weight | None = None
    final_weight: Weight | None = None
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
    progress_weight: float
    final_weight: float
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
    weights_locked: bool


class PublicLecturer(BaseModel):
    """Public contact for an eligible course lecturer."""

    lecturer_code: str
    full_name: str
    email: str
    department_name: str | None
