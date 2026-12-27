from datetime import time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.courses.validations import check_schedule
from app.shared.schemas import CourseStatus, PatchModel, Title
from app.shared.types import BodyId


ClassCode = Annotated[str, Field(min_length=1, max_length=20)]
Weekday = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ClockTime = Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]
Room = Annotated[str, Field(min_length=1, max_length=50)]
Capacity = Annotated[int, Field(strict=True, ge=1, le=800)]


class CourseClassBase(BaseModel):
    """Fields for a class offering with one weekly meeting and one assigned lecturer."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    course_offering_id: BodyId
    class_code: ClassCode
    lecturer: Title
    room: Room
    day_of_week: Weekday
    start_time: ClockTime
    end_time: ClockTime
    capacity: Capacity
    status: CourseStatus = "Active"

    check_schedule = model_validator(mode="after")(check_schedule)


class CourseClassCreate(CourseClassBase):
    """Request to schedule one class for an offering."""


class CourseClassUpdate(PatchModel):
    """PATCH request for the supplied class, schedule, capacity or assignment fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    course_offering_id: BodyId | None = None
    class_code: ClassCode | None = None
    lecturer: Title | None = None
    room: Room | None = None
    day_of_week: Weekday | None = None
    start_time: ClockTime | None = None
    end_time: ClockTime | None = None
    capacity: Capacity | None = None
    status: CourseStatus | None = None


class CourseClassResponse(BaseModel):
    """Class detail returned with the lecturer name and weekly schedule."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    course_offering_id: BodyId
    class_code: str
    lecturer: str
    room: str
    day_of_week: str
    start_time: str
    end_time: str
    capacity: int
    status: str


ScheduleTime = Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$")]
ClassStatus = Literal["Open", "Closed"]
Day = Annotated[int, Field(strict=True, ge=1, le=7)]


class ManagedClassCreate(BaseModel):
    """Create a complete schedule and first assignment together."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    offering_id: BodyId
    class_code: ClassCode
    lecturer_id: BodyId
    room: Room
    day_of_week: Day
    start_time: ScheduleTime
    end_time: ScheduleTime
    capacity: Capacity
    status: ClassStatus = "Open"


class ManagedClassPatch(PatchModel):
    """Edit only supplied fields. Reassignment has its own PUT operation."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    offering_id: BodyId | None = None
    class_code: ClassCode | None = None
    room: Room | None = None
    day_of_week: Day | None = None
    start_time: ScheduleTime | None = None
    end_time: ScheduleTime | None = None
    capacity: Capacity | None = None
    status: ClassStatus | None = None


class ManagedClassResponse(BaseModel):
    """Persisted class, numeric lecturer assignment and seat counts."""

    id: int
    offering_id: int
    class_code: str
    lecturer_id: int
    lecturer_name: str
    room: str
    day_of_week: int
    start_time: time
    end_time: time
    capacity: int
    course_code: str
    title: str
    department_name: str
    academic_year: int
    semester: int
    term: int
    is_current: bool
    enrolled_count: int
    remaining_seats: int
    status: str
