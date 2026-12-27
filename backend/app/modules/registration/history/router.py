from typing import Annotated

from fastapi import Query

from . import service
from .schemas import HistoryFilterQuery, HistoryResponse
from app.modules.registration.http import StudentId, registration_router


router = registration_router()


@router.get("/history", response_model=HistoryResponse)
def list_history(student_id: StudentId, filters: Annotated[HistoryFilterQuery, Query()]):
    """Read the student's own enrollments and grades from previous terms."""
    return service.list_history(student_id, filters)
