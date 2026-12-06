from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..shared.schemas import Title


class LecturerCourseParticipationsBase(BaseModel):
    lecturer: Title
    course_id: list[str] = Field(min_length=1, description="Catalog IDs in request order")
    course_name: list[str] = Field(min_length=1, description="Catalog titles in the same order as course_id")

    @model_validator(mode="after")
    def check_course_pairs(self):
        """Require a distinct positive SQL integer ID for each submitted title."""
        if len(self.course_id) != len(self.course_name):
            raise ValueError("Provide one course name per course ID")
        seen = set()
        for raw_id in self.course_id:
            if not raw_id.isascii() or not raw_id.isdecimal() or len(raw_id) > 10:
                raise ValueError("Course IDs must be positive SQL Server integers")
            course_id = int(raw_id)
            if not 1 <= course_id <= 2_147_483_647:
                raise ValueError("Course IDs must be positive SQL Server integers")
            if course_id in seen:
                raise ValueError("Course IDs must be unique within a participation request")
            seen.add(course_id)
        return self


class LecturerCourseParticipationCreate(LecturerCourseParticipationsBase):
    """Lecturer and course references in the existing participation payload."""


class LecturerCourseParticipationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lecturer: str
    course_id: list[str]
    course_name: list[str]
