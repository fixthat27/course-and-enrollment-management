from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool

from app.shared.schemas import PatchModel
from app.shared.types import UtcDateTime


AcademicYear = Annotated[int, Field(strict=True, ge=1930, le=2100)]
Semester = Annotated[int, Field(strict=True, ge=1, le=3)]


class WindowFields(BaseModel):
    """Manager-supplied boundaries must carry an explicit timezone."""

    is_current: StrictBool = False
    course_reg_start: AwareDatetime | None = None
    course_reg_end: AwareDatetime | None = None
    class_reg_start: AwareDatetime | None = None
    class_reg_end: AwareDatetime | None = None


class TermBase(WindowFields):
    """Academic year and semester returned by term lookup and accepted for creation."""

    model_config = ConfigDict(extra="forbid")

    academic_year: AcademicYear
    semester: Semester


class TermUpdate(PatchModel, WindowFields):
    """PATCH fields for the academic year and semester of an existing term."""

    model_config = ConfigDict(extra="forbid")

    nullable_fields = frozenset({"course_reg_start", "course_reg_end", "class_reg_start", "class_reg_end"})

    academic_year: AcademicYear | None = None
    semester: Semester | None = None


class TermResponse(TermBase):
    """Academic term with a stable selection ID."""

    id: int
    course_reg_start: UtcDateTime | None
    course_reg_end: UtcDateTime | None
    class_reg_start: UtcDateTime | None
    class_reg_end: UtcDateTime | None
    course_reg_open: bool
    class_reg_open: bool
