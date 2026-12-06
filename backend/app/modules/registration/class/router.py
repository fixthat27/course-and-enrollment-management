from fastapi import Response

from . import service
from .schemas import ClassRequestCreate, ClassRequestListResponse, ClassRequestUpdate
from app.modules.registration.http import Filters, RequestId, StudentId, registration_router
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
