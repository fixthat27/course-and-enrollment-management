from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.shared.schemas import PatchModel


AcademicYear = Annotated[int, Field(strict=True, ge=1930, le=2100)]
Semester = Annotated[int, Field(strict=True, ge=1, le=3)]


class TermBase(BaseModel):
    """Academic year and semester returned by term lookup and accepted for creation."""

    model_config = ConfigDict(extra="forbid")

    academic_year: AcademicYear
    semester: Semester


class TermUpdate(PatchModel):
    """PATCH fields for the academic year and semester of an existing term."""

    model_config = ConfigDict(extra="forbid")

    academic_year: AcademicYear | None = None
    semester: Semester | None = None


class TermResponse(TermBase):
    """Academic term with a stable selection ID."""

    id: int
