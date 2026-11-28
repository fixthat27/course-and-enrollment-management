"""HTTP routes for the student's own course and class requests."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
import pyodbc

from app.core.exceptions import AppError
from app.modules.identity.dependencies import get_current_user
from app.modules.registration import service
from app.modules.registration.schemas import (
    MAX_SQL_INT,
    ClassRequestCreate,
    ClassRequestListResponse,
    ClassRequestLockResponse,
    ClassRequestResponse,
    ClassRequestUpdate,
    CourseRequestCreate,
    CourseRequestListResponse,
    CourseRequestLock,
    CourseRequestLockResponse,
    CourseRequestResponse,
    ErrorResponse,
    RegistrationFilterQuery,
)

logger = logging.getLogger(__name__)


def _error_response(status_code, code, message, details=None, headers=None):
    if status_code == 401 and headers is None:
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={"error": {"code": code, "message": message, "details": details or {}}},
    )


class RegistrationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                fields = [
                    {"location": error["loc"], "type": error["type"]}
                    for error in exc.errors()
                ]
                return _error_response(422, "VALIDATION_ERROR", "Invalid request fields.", {"fields": fields})
            except HTTPException as exc:
                # The integrated Identity dependency uses HTTPException for bearer errors.
                if exc.status_code == 401:
                    return _error_response(
                        401, "UNAUTHENTICATED", "Authentication is required.", headers=exc.headers,
                    )
                raise
            except AppError as exc:
                return _error_response(
                    exc.status_code, getattr(exc, "code", "INTERNAL_ERROR"),
                    exc.message, getattr(exc, "details", None),
                )
            except (pyodbc.Error, ResponseValidationError) as exc:
                logger.error("Registration route %s failed (%s)", self.name, type(exc).__name__)
                return _error_response(500, "INTERNAL_ERROR", "Registration could not be processed.")

        return handle


def _student_id(user: Annotated[dict, Depends(get_current_user)]) -> int:
    # main's require_roles compares case-sensitively and does not check account status.
    service.require_active_student(user)
    return user["id"]


StudentId = Annotated[int, Depends(_student_id)]
RequestId = Annotated[int, Path(gt=0, le=MAX_SQL_INT)]
Filters = Annotated[RegistrationFilterQuery, Query()]

router = APIRouter(
    prefix="/student",
    tags=["Registration"],
    route_class=RegistrationRoute,
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        403: {"model": ErrorResponse, "description": "Student account or profile is invalid"},
        404: {"model": ErrorResponse, "description": "Resource unavailable"},
        409: {"model": ErrorResponse, "description": "Registration conflict"},
        422: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Registration could not be processed"},
    },
)


@router.get("/course-requests", response_model=CourseRequestListResponse)
def list_course_requests(student_id: StudentId, filters: Filters):
    return service.list_course_requests(student_id, filters)


@router.post("/course-requests", response_model=CourseRequestResponse, status_code=201)
def create_course_request(student_id: StudentId, payload: CourseRequestCreate):
    return service.create_course_request(student_id, payload.offering_id)


@router.post("/course-requests/lock", response_model=CourseRequestLockResponse)
def lock_course_requests(student_id: StudentId, payload: CourseRequestLock):
    return service.lock_course_requests(student_id, payload.term_id)


@router.delete("/course-requests/{id}", status_code=204)
def delete_course_request(student_id: StudentId, id: RequestId):
    service.delete_course_request(student_id, id)
    return Response(status_code=204)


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


@router.post("/class-requests/{id}/lock", response_model=ClassRequestLockResponse)
def lock_class_request(student_id: StudentId, id: RequestId):
    return service.lock_class_request(student_id, id)
