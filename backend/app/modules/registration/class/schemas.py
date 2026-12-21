from datetime import time

from pydantic import BaseModel

from app.modules.registration.schemas import ClassRequestResponse, PageResponse, RegistrationInput
from app.shared.types import BodyId


class ClassRequestCreate(RegistrationInput):
    """Request to choose a class for a locked course request."""

    course_request_id: BodyId
    class_id: BodyId


class ClassRequestUpdate(RegistrationInput):
    """Request to replace the class on a Selected class request."""

    class_id: BodyId


class ClassRequestListItem(ClassRequestResponse):
    """Class selection with its term and display code for the student list."""

    term_id: int
    class_code: str


class ClassRequestListResponse(PageResponse):
    """Page of the authenticated student’s class selections."""

    items: list[ClassRequestListItem]


class OfferingClass(BaseModel):
    """Weekly class schedule and occupancy snapshot, including unassigned classes."""

    id: int
    offering_id: int
    class_code: str
    lecturer_id: int | None
    lecturer_name: str | None
    room: str | None
    day_of_week: int | None
    start_time: time | None
    end_time: time | None
    capacity: int
    enrolled_count: int
    remaining_seats: int
    status: str


class OfferingClassPage(PageResponse):
    items: list[OfferingClass]
