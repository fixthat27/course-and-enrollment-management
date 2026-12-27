from typing import Annotated

from fastapi import Query, status

from . import service
from .schemas import (
    PublicLecturer, CourseCreate, CourseResponse, CourseUpdate, ManagerCourseCreate, ManagerCourseResponse, ManagerCourseUpdate,
)
from app.shared.types import ListSort, QueryId
from app.shared.http import Account, MANAGER, Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("/courses", "Courses")
manager_router = catalog_router("/manager/courses", "Courses", manager=True)


@router.get("", response_model=list[CourseResponse])
def get_courses(
    user: Account,
    sort: ListSort = "department",
    q: Annotated[str | None, Query(max_length=255)] = None,
    department_id: QueryId | None = None,
    course_code: Annotated[str | None, Query(max_length=255, description="Course code")] = None,
    course_title: Annotated[str | None, Query(max_length=255, description="Course title")] = None,
    department_name: Annotated[str | None, Query(max_length=255, description="Department name")] = None,
):
    """List courses by text or department, across all terms."""
    return service.list_courses(
        course_code, course_title, department_name,
        sort=sort, active_only=user["role"].casefold() != "manager", q=q, department_id=department_id,
    )


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(course_id: RecordId, user: Account):
    """Read one course catalog entry by ID."""
    record = service.get_course(course_id)
    if record and user["role"].casefold() != "manager" and record["status"] != "Active":
        record = None
    return require_found(record, "Course")


@router.post("", dependencies=[MANAGER], response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate):
    """Create a course catalog entry and return the persisted record."""
    return service.create_course(payload)


@router.patch("/{course_id}", dependencies=[MANAGER], response_model=CourseResponse)
def update_course(course_id: RecordId, payload: CourseUpdate):
    """Update the course catalog entry identified by the path."""
    record = service.update_course(course_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course")


@manager_router.delete("/{course_id}", status_code=204)
@router.delete("/{course_id}", dependencies=[MANAGER], status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: RecordId):
    """Delete the course catalog entry when no dependent record uses it."""
    require_found(service.delete_course(course_id), "Course")


@manager_router.get("", response_model=Page[ManagerCourseResponse])
def list_managed_courses(page: Paging, q: str | None = None, inactive_only: bool | None = None, sort: ListSort = "department"):
    return service.list_page(*page, q, inactive_only, sort)


@manager_router.get("/{course_id}", response_model=ManagerCourseResponse)
def managed_course(course_id: RecordId):
    return require_found(service.get_course(course_id), "Course")


@manager_router.post("", response_model=ManagerCourseResponse, status_code=201)
def create_managed_course(payload: ManagerCourseCreate):
    return service.create_course(payload.model_dump())


@manager_router.patch("/{course_id}", response_model=ManagerCourseResponse)
def update_managed_course(course_id: RecordId, payload: ManagerCourseUpdate):
    return require_found(service.update_course(course_id, payload.model_dump(exclude_unset=True)), "Course")


@router.get("/{course_id}/lecturers", response_model=Page[PublicLecturer])
def course_lecturers(course_id: RecordId, user: Account, page: Paging, sort: ListSort = "department"):
    return require_found(service.eligible_lecturers(course_id, user, *page, sort), "Course")
