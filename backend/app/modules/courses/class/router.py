from fastapi import status

from . import service
from .schemas import (
    CourseClassCreate, CourseClassResponse, CourseClassUpdate,
    ManagedClassCreate, ManagedClassPatch, ManagedClassResponse,
)
from ..participation.schemas import LecturerSelection
from app.shared.types import ListSort
from app.shared.http import MANAGER, Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("/courses/classes", "Course Classes")
manager_router = catalog_router("/manager/classes", "Course Classes", manager=True)


@router.get("/{class_id}", response_model=CourseClassResponse)
def get_course_class(class_id: RecordId):
    """Read one scheduled course class by ID."""
    return require_found(service.get_course_class(class_id), "Course class")


@router.post("", dependencies=[MANAGER], response_model=CourseClassResponse, status_code=status.HTTP_201_CREATED)
def create_course_class(payload: CourseClassCreate):
    """Create a scheduled course class and return the persisted record."""
    return service.create_course_class(payload)


@router.patch("/{class_id}", dependencies=[MANAGER], response_model=CourseClassResponse)
def update_course_class(class_id: RecordId, payload: CourseClassUpdate):
    """Update the scheduled course class identified by the path."""
    record = service.update_course_class(class_id, payload.model_dump(exclude_unset=True))
    return require_found(record, "Course class")


@manager_router.delete("/{class_id}", status_code=204)
@router.delete("/{class_id}", dependencies=[MANAGER], status_code=status.HTTP_204_NO_CONTENT)
def delete_course_class(class_id: RecordId):
    """Delete the scheduled course class when no dependent record uses it."""
    require_found(service.delete_course_class(class_id), "Course class")


@manager_router.get("", response_model=Page[ManagedClassResponse])
def list_managed_classes(page: Paging, q: str | None = None, archive: bool | None = None,
                         is_current: bool | None = None, sort: ListSort = "department"):
    return service.list_page(*page, q, archive, is_current, sort)


@manager_router.get("/{class_id}", response_model=ManagedClassResponse)
def managed_class(class_id: RecordId):
    return require_found(service.get_managed_class(class_id), "Class")


@manager_router.post("", response_model=ManagedClassResponse, status_code=201)
def create_managed_class(payload: ManagedClassCreate):
    return service.create_managed_class(payload)


@manager_router.patch("/{class_id}", response_model=ManagedClassResponse)
def edit_managed_class(class_id: RecordId, payload: ManagedClassPatch):
    return require_found(service.update_managed_class(class_id, payload), "Class")


@manager_router.put("/{class_id}/lecturer", response_model=ManagedClassResponse)
def assign_lecturer(class_id: RecordId, payload: LecturerSelection):
    return require_found(service.assign_lecturer(class_id, payload.lecturer_id), "Class")
