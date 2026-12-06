from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.courses.validations import check_schedule
from app.shared.schemas import CourseCode, CourseStatus, PatchModel, Title


Weekday = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ClockTime = Annotated[str, Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]
Room = Annotated[str, Field(min_length=1, max_length=50)]
Capacity = Annotated[int, Field(ge=1, le=800)]


class CourseClassBase(BaseModel):
    """Fields for a class offering with one weekly meeting and one assigned lecturer."""

    course_offering_id: int
    class_code: CourseCode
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
    """Class detail returned with the lecturer name and weekly schedule."""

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
