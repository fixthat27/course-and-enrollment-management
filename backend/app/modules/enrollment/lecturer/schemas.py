from datetime import time
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictFloat, model_validator

from app.shared.types import EnrollmentStatus, ListSort, MAX_SQL_INT, QueryId

from .validations import check_precision


class AssignmentQuery(BaseModel):
    """Lecturer filters including the portal's sort selector."""

    model_config = ConfigDict(extra="forbid")
    is_current: bool
    term_id: QueryId | None = None
    q: str | None = Field(None, max_length=255)
    sort: ListSort = "department"
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0, le=MAX_SQL_INT)


class Assignment(BaseModel):
    """Class assigned to the authenticated lecturer."""

    id: int
    class_code: str
    offering_id: int
    course_code: str
    title: str
    term_id: int
    academic_year: int
    semester: int
    is_current: bool
    room: str
    day_of_week: int
    start_time: time
    end_time: time
    capacity: int
    enrolled_count: int
    status: str


Score = Annotated[StrictFloat, Field(ge=0, le=10, multiple_of=0.01), AfterValidator(check_precision)]


class GradePatch(BaseModel):
    """Only supplied numeric components are changed, including explicit nulls."""

    model_config = ConfigDict(extra="forbid")
    progress_score: Score | None = None
    final_score: Score | None = None

    @model_validator(mode="after")
    def require_component(self):
        if not self.model_fields_set:
            raise ValueError("Supply at least one score")
        return self


class Grades(BaseModel):
    """Numeric components and the database-derived letter."""

    progress_score: float | None
    final_score: float | None
    letter_grade: str | None
    status: EnrollmentStatus


class RosterRow(Grades):
    """Student enrolled in an assigned class."""

    enrollment_id: int
    student_id: int
    student_code: str
    full_name: str
    email: str


class Enrollment(Grades):
    """Enrollment after grading or completion."""

    id: int
    class_request_id: int
