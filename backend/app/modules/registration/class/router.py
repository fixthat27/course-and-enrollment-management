from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.modules.identity.auth.dependencies import get_current_user
from app.shared.types import MAX_SQL_INT

from . import service
from .schemas import ClassRequestCreate, ClassRequestListResponse, ClassRequestUpdate, OfferingClassPage
from app.modules.registration.http import Filters, RegistrationRoute, RequestId, StudentId, registration_router
from app.modules.registration.schemas import ClassRequestResponse


router = registration_router()


@router.get("/class-requests", response_model=ClassRequestListResponse)
def list_class_requests(student_id: StudentId, filters: Filters):
    return service.list_class_requests(student_id, filters)


@router.post("/class-requests", response_model=ClassRequestResponse, status_code=201)
def create_class_request(student_id: StudentId, payload: ClassRequestCreate):
    return service.create_class_request(student_id, payload.course_request_id, payload.class_id)


@router.patch("/class-requests/{id}", response_model=ClassRequestResponse)
def replace_class_request(student_id: StudentId, id: RequestId, payload: ClassRequestUpdate):
    return service.replace_class_request(student_id, id, payload.class_id)


@router.delete("/class-requests/{id}", status_code=204)
def delete_class_request(student_id: StudentId, id: RequestId):
    service.delete_class_request(student_id, id)
    return Response(status_code=204)


schedule_router = APIRouter(tags=["Registration"], route_class=RegistrationRoute)


@schedule_router.get("/offerings/{offering_id}/classes", response_model=OfferingClassPage)
def list_offering_classes(
    offering_id: RequestId,
    user: Annotated[dict, Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_SQL_INT)] = 0,
):
    """Browse classes for an offering. A seat is confirmed only on lock."""
    return service.list_offering_classes(offering_id, user, limit, offset)
