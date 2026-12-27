from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.shared.exceptions import CommandError
from app.shared.http import Account, CatalogRoute, ErrorResponse, Page, Paging, RecordId

from . import service
from .schemas import Assignment, AssignmentQuery, Enrollment, GradePatch, RosterRow

router = APIRouter(
    prefix="/lecturer", tags=["Lecturer"], route_class=CatalogRoute,
    responses={code: {"model": ErrorResponse} for code in (401, 403, 404, 409, 422, 500)},
)


def lecturer_id(user: Account):
    if user["role"].casefold() != "lecturer":
        raise CommandError("Lecturer permission required", "FORBIDDEN", 403)
    return user["id"]


LecturerId = Annotated[int, Depends(lecturer_id)]


@router.get("/classes", response_model=Page[Assignment])
def assignments(lecturer: LecturerId, filters: Annotated[AssignmentQuery, Query()]):
    return service.assignments(lecturer, filters)


@router.get("/classes/{id}/students", response_model=Page[RosterRow])
def students(id: RecordId, lecturer: LecturerId, page: Paging):
    return service.roster(lecturer, id, page)


@router.patch("/enrollments/{id}/grade", response_model=Enrollment)
def grade(id: RecordId, lecturer: LecturerId, payload: GradePatch):
    return service.save(lecturer, id, payload)


async def no_body(request: Request):
    if await request.body():
        raise CommandError("Completion does not accept a body")


@router.post("/enrollments/{id}/complete", response_model=Enrollment, dependencies=[Depends(no_body)])
def complete(id: RecordId, lecturer: LecturerId):
    return service.save(lecturer, id)
