from fastapi import Response

from . import service
from .schemas import CourseRequestCreate, CourseRequestListResponse, CourseRequestResponse
from app.modules.registration.http import Filters, RequestId, StudentId, registration_router


router = registration_router()


@router.get("/course-requests", response_model=CourseRequestListResponse)
def list_course_requests(student_id: StudentId, filters: Filters):
    return service.list_course_requests(student_id, filters)


@router.post("/course-requests", response_model=CourseRequestResponse, status_code=201)
def create_course_request(student_id: StudentId, payload: CourseRequestCreate):
    return service.create_course_request(student_id, payload.offering_id)


@router.delete("/course-requests/{id}", status_code=204)
def delete_course_request(student_id: StudentId, id: RequestId):
    service.delete_course_request(student_id, id)
    return Response(status_code=204)
