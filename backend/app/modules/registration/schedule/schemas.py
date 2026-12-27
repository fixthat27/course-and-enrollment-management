from datetime import time

from pydantic import BaseModel

from app.modules.registration.schemas import PageQuery, PageResponse
from app.shared.types import QueryId


class ScheduleFilterQuery(PageQuery):
    """Required term and page bounds for the authenticated student's timetable."""

    term_id: QueryId


class Meeting(BaseModel):
    """Weekly meeting of one confirmed class."""

    enrollment_id: int
    class_id: int
    class_code: str
    course_code: str
    title: str
    room: str
    day_of_week: int
    start_time: time
    end_time: time
    lecturer_name: str


class ScheduleResponse(PageResponse):
    """Page of the authenticated student's timetable."""

    items: list[Meeting]
