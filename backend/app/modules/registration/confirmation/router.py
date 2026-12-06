from . import service
from .schemas import ClassRequestLockResponse, CourseRequestLock, CourseRequestLockResponse
from app.modules.registration.http import RequestId, StudentId, registration_router


router = registration_router()


@router.post("/course-requests/lock", response_model=CourseRequestLockResponse)
def lock_course_requests(student_id: StudentId, payload: CourseRequestLock):
    return service.lock_course_requests(student_id, payload.term_id)


@router.post("/class-requests/{id}/lock", response_model=ClassRequestLockResponse)
def lock_class_request(student_id: StudentId, id: RequestId):
    return service.lock_class_request(student_id, id)
