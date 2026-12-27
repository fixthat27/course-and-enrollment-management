from typing import Annotated

from fastapi import Query

from . import service
from .schemas import ScheduleFilterQuery, ScheduleResponse
from app.modules.registration.http import StudentId, registration_router


router = registration_router()


@router.get("/schedule", response_model=ScheduleResponse)
def list_schedule(student_id: StudentId, filters: Annotated[ScheduleFilterQuery, Query()]):
    """Read the student's own confirmed classes in one term."""
    return service.list_schedule(student_id, filters)
