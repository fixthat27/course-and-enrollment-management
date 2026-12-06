from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.routing import APIRoute

from app.core.exceptions import AppError
from app.modules.identity.dependencies import get_current_user
from app.modules.student_enrollments import service
from app.modules.student_enrollments.schemas import (
    MyEnrollmentFilterQuery,
    StudentEnrollmentFilterQuery,
    StudentEnrollmentResponse,
)

class EnrollmentRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except AppError as exc:
                headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
                raise HTTPException(exc.status_code, detail=exc.message, headers=headers) from exc

        return handle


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
