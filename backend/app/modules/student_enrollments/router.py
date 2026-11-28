from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.exceptions import AppError
from app.modules.identity.dependencies import get_current_user
from app.modules.student_enrollments import service
from app.modules.student_enrollments.schemas import (
    MyEnrollmentFilterQuery,
    StudentEnrollmentFilterQuery,
    StudentEnrollmentResponse,
)

router = APIRouter(prefix="/student-enrollments", tags=["Student Enrollments"])


def _to_http_error(exc: AppError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get(
    "",
    response_model=list[StudentEnrollmentResponse],
    summary="List student enrollments (Manager: all, Lecturer: own classes)",
)
def get_enrollments(
    filters: Annotated[StudentEnrollmentFilterQuery, Query()],
    current_user: dict = Depends(get_current_user),
):
    try:
        return service.list_enrollments(filters, current_user)
    except AppError as exc:
        raise _to_http_error(exc) from exc


# Declared before "/{enrollment_id}" so "me" is never parsed as an ID
@router.get(
    "/me",
    response_model=list[StudentEnrollmentResponse],
    summary="List the current student's enrollments",
)
def get_my_enrollments(
    filters: Annotated[MyEnrollmentFilterQuery, Query()],
    current_user: dict = Depends(get_current_user),
):
    try:
        return service.list_my_enrollments(filters, current_user)
    except AppError as exc:
        raise _to_http_error(exc) from exc


@router.get(
    "/{enrollment_id}",
    response_model=StudentEnrollmentResponse,
    summary="Get a student enrollment by ID",
)
def get_enrollment(
    enrollment_id: int,
    current_user: dict = Depends(get_current_user),
):
    try:
        return service.get_enrollment(enrollment_id, current_user)
    except AppError as exc:
        raise _to_http_error(exc) from exc
