from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.courses.validations import check_course_pairs
from app.shared.schemas import Title
from app.shared.types import BodyId


class LecturerCourseParticipationsBase(BaseModel):
    """Lecturer and ordered course ID/title pairs used for participation commands."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    lecturer: Title
    course_id: list[str] = Field(min_length=1, description="Catalog IDs in request order")
    course_name: list[str] = Field(min_length=1, description="Catalog titles in the same order as course_id")

    check_course_pairs = model_validator(mode="after")(check_course_pairs)


class LecturerCourseParticipationCreate(LecturerCourseParticipationsBase):
    """Request to add lecturer-course pairs or replace the identified pair."""


class LecturerCourseParticipationResponse(BaseModel):
    """Participation detail or batch result identified by the first pair created."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    lecturer: str
    course_id: list[str]
    course_name: list[str]


class LecturerSelection(BaseModel):
    """A Manager-selected lecturer for participation or assignment."""

    model_config = ConfigDict(extra="forbid")

    lecturer_id: BodyId


class ParticipationResponse(BaseModel):
    """One newly created lecturer-course link."""

    id: int
    course_id: int
    lecturer_id: int


class CourseLecturer(BaseModel):
    """Participant identity and current eligibility for class assignment."""

    participation_id: int
    lecturer_id: int
    lecturer_code: str
    full_name: str
    account_status: str
    eligible: bool
