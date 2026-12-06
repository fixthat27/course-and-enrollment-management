"""Request and response models for the existing /courses endpoints."""

from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


CourseCode = Annotated[str, Field(min_length=1, max_length=10)]
Title = Annotated[str, Field(min_length=1, max_length=255)]
Description = Annotated[str, Field(max_length=500)]
Credits = Annotated[int, Field(ge=0, le=5)]
CourseStatus = Literal["Active", "Inactive"]
OfferingStatus = Literal["Open", "Closed"]
AcademicYear = Annotated[int, Field(ge=1930, le=2100)]
Semester = Annotated[int, Field(ge=1, le=3)]
Weekday = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ClockTime = Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]
Room = Annotated[str, Field(min_length=1, max_length=50)]
Capacity = Annotated[int, Field(ge=1, le=800)]


class _PatchModel(BaseModel):
    """Allow omission of fields while rejecting null for non-nullable columns."""

    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def check_explicit_nulls(self):
        """Reject explicit nulls except on fields the database permits clearing."""
        for field in self.model_fields_set - self.nullable_fields:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class CourseBase(BaseModel):
    course_code: CourseCode
    title: Title
    description: Description | None = None
    credits: Credits
    department_id: int = 1
    status: CourseStatus = "Active"


class CourseCreate(CourseBase):
    """Fields accepted when creating a catalog entry."""


class CourseUpdate(_PatchModel):
    nullable_fields = frozenset({"description"})

    course_code: CourseCode | None = None
    title: Title | None = None
    description: Description | None = None
    credits: Credits | None = None
    department_id: int | None = None
    status: CourseStatus | None = None


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    title: str
    description: str | None = None
    credits: int
    department_id: int
    status: str


# Retain the names used by earlier callers.
CreateCourseRequest = CourseCreate
UpdateCourseRequest = CourseUpdate
CourseInformationResponse = CourseResponse


class TermBase(BaseModel):
    academic_year: AcademicYear
    semester: Semester


class TermUpdate(_PatchModel):
    academic_year: AcademicYear | None = None
    semester: Semester | None = None


class CourseOfferingBase(BaseModel):
    course_id: int
    term_id: int
    status: OfferingStatus = "Open"


class CourseOfferingCreate(CourseOfferingBase):
    """Course and term pair to open for registration."""


class CourseOfferingUpdate(_PatchModel):
    course_id: int | None = None
    term_id: int | None = None
    status: OfferingStatus | None = None


class CourseOfferingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    term_id: int
    status: str


class CourseClassBase(BaseModel):
    course_offering_id: int
    class_code: CourseCode
    lecturer: Title
    room: Room
    day_of_week: Weekday
    start_time: ClockTime
    end_time: ClockTime
    capacity: Capacity
    status: CourseStatus = "Active"

    @model_validator(mode="after")
    def check_schedule(self):
        """The API accepts normalized HH:mm strings, so lexical order is time order."""
        if self.start_time >= self.end_time:
            raise ValueError("end_time must be later than start_time")
        return self


class CourseClassCreate(CourseClassBase):
    """Fields accepted for one scheduled class."""


class CourseClassUpdate(_PatchModel):
    course_offering_id: int | None = None
    class_code: CourseCode | None = None
    lecturer: Title | None = None
    room: Room | None = None
    day_of_week: Weekday | None = None
    start_time: ClockTime | None = None
    end_time: ClockTime | None = None
    capacity: Capacity | None = None
    status: CourseStatus | None = None


class CourseClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_offering_id: int
    class_code: str
    lecturer: str
    room: str
    day_of_week: str
    start_time: str
    end_time: str
    capacity: int
    status: str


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
