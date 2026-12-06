from typing import Annotated

from pydantic import BaseModel, Field

from ..shared.schemas import PatchModel


AcademicYear = Annotated[int, Field(ge=1930, le=2100)]
Semester = Annotated[int, Field(ge=1, le=3)]


class TermBase(BaseModel):
    academic_year: AcademicYear
    semester: Semester


class TermUpdate(PatchModel):
    academic_year: AcademicYear | None = None
    semester: Semester | None = None
