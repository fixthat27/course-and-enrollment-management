from typing import Annotated

from fastapi import Query, status

from . import service
from .schemas import CourseOfferingCreate, CourseOfferingResponse, CourseOfferingUpdate
from app.shared.types import ListSort
from app.shared.http import Account, MANAGER, Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("/courses/offerings", "Course Offerings")
manager_router = catalog_router("/manager/offerings", "Course Offerings", manager=True)


@router.get("", response_model=list[CourseOfferingResponse])
def get_offerings(
    user: Account,
    sort: ListSort = "department",
    course_code: Annotated[str | None, Query(max_length=255)] = None,
    course_title: Annotated[str | None, Query(max_length=255)] = None,
    department_name: Annotated[str | None, Query(max_length=255)] = None,
    term: Annotated[str | None, Query(max_length=255, description="Part of the term code, e.g. 20261")] = None,
):
    """Search offering details by course, department and term, including closed offerings for Managers."""
    return service.get_offerings(
        course_code, course_title, department_name, term, sort=sort, open_only=user["role"].casefold() != "manager",
        student_id=user["id"] if user["role"].casefold() == "student" else None,
    )


@manager_router.get("/{course_offering_id}", response_model=CourseOfferingResponse)
@router.get("/{course_offering_id}", response_model=CourseOfferingResponse)
def get_course_offering(course_offering_id: RecordId, user: Account):
    """Read one course offering by ID."""
    record = service.get_course_offering(course_offering_id)
    if record and user["role"].casefold() != "manager":
        if not record["is_current"] or record["status"] != "Open" or record["course_status"] != "Active":
            record = None
    return require_found(record, "Course offering")


@manager_router.post("", response_model=CourseOfferingResponse, status_code=status.HTTP_201_CREATED)
@router.post("", dependencies=[MANAGER], response_model=CourseOfferingResponse, status_code=status.HTTP_201_CREATED)
def create_course_offering(payload: CourseOfferingCreate):
    """Create a course offering and return the persisted record."""
    return service.create_course_offering(payload)


@manager_router.patch("/{course_offering_id}", response_model=CourseOfferingResponse)
@router.patch("/{course_offering_id}", dependencies=[MANAGER], response_model=CourseOfferingResponse)
def update_course_offering(course_offering_id: RecordId, payload: CourseOfferingUpdate):
    """Update the course offering identified by the path."""
    record = service.update_course_offering(course_offering_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course offering")


@manager_router.delete("/{course_offering_id}", status_code=status.HTTP_204_NO_CONTENT)
@router.delete("/{course_offering_id}", dependencies=[MANAGER], status_code=status.HTTP_204_NO_CONTENT)
def delete_course_offering(course_offering_id: RecordId):
    """Delete the course offering when no dependent record uses it."""
    require_found(service.delete_course_offering(course_offering_id), "Course offering")


@manager_router.get("", response_model=Page[CourseOfferingResponse])
def list_managed_offerings(page: Paging, q: str | None = None, archive: bool | None = None,
                         is_current: bool | None = None, sort: ListSort = "department"):
    return service.list_page(*page, q, archive, is_current, sort)
