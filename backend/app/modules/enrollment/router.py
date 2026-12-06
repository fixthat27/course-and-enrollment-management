from typing import Annotated

from fastapi import APIRouter, Depends, Query

from .schemas import (
    MyEnrollmentFilterQuery,
    StudentEnrollmentFilterQuery,
    StudentEnrollmentResponse,
)
from app.modules.enrollment import service
from app.modules.enrollment.http import EnrollmentRoute
from app.modules.identity.auth.dependencies import get_current_user


router = APIRouter(
    prefix="/student-enrollments", tags=["Student Enrollments"], route_class=EnrollmentRoute
)


@router.get(
    "",
    response_model=list[StudentEnrollmentResponse],
    summary="List student enrollments (Manager: all, Lecturer: own classes)",
)
def get_enrollments(
    filters: Annotated[StudentEnrollmentFilterQuery, Query()],
    current_user: dict = Depends(get_current_user),
):
    return service.list_enrollments(filters, current_user)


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
    return service.list_my_enrollments(filters, current_user)


@router.get(
    "/{enrollment_id}",
    response_model=StudentEnrollmentResponse,
    summary="Get a student enrollment by ID",
)
def get_enrollment(
    enrollment_id: int,
    current_user: dict = Depends(get_current_user),
):
    return service.get_enrollment(enrollment_id, current_user)
