from typing import Annotated

from pydantic import BaseModel, Field

from app.shared.schemas import PatchModel


AcademicYear = Annotated[int, Field(ge=1930, le=2100)]
Semester = Annotated[int, Field(ge=1, le=3)]


class TermBase(BaseModel):
    """Academic year and semester returned by term lookup and accepted for creation."""

    academic_year: AcademicYear
    semester: Semester


class TermUpdate(PatchModel):
    """PATCH fields for the academic year and semester of an existing term."""

    academic_year: AcademicYear | None = None
    semester: Semester | None = None
