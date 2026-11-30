"""HTTP handlers for the existing course catalog and management endpoints."""

from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.modules.courses import service
from app.modules.courses.schemas import (
    CourseClassCreate,
    CourseClassResponse,
    CourseClassUpdate,
    CourseCreate,
    CourseOfferingCreate,
    CourseOfferingResponse,
    CourseOfferingUpdate,
    CourseResponse,
    CourseUpdate,
    LecturerCourseParticipationCreate,
    LecturerCourseParticipationResponse,
    TermBase,
)

router = APIRouter(prefix="/courses", tags=["Courses"])


def _found(record, resource: str):
    """Map a missing record or unsuccessful deletion to the existing 404 response."""
    if record is None or record is False:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"{resource} not found")
    return record


@contextmanager
def _command_errors(status_code: int):
    """Keep the existing HTTP error convention for create, patch and delete commands."""
    try:
        yield
    except ValueError as exc:
        raise HTTPException(status_code, detail=str(exc)) from exc


@router.get("", response_model=list[CourseResponse])
def get_courses(
    q: Annotated[str | None, Query(max_length=255, description="Text in the course code or title")] = None,
    department_id: Annotated[int | None, Query(gt=0)] = None,
    lecturer_id: Annotated[int | None, Query(gt=0, description="Lecturer's user ID")] = None,
):
    """List courses by text, department or lecturer participation, across all terms."""
    return service.list_courses(q, department_id, lecturer_id)


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(course_id: int):
    """Read one course catalog entry by ID."""
    return _found(service.get_course(course_id), "Course")


@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate):
    """Create a course catalog entry and return the persisted record."""
    with _command_errors(status.HTTP_409_CONFLICT):
        return service.create_course(payload)


@router.patch("/{course_id}", response_model=CourseResponse)
def update_course(course_id: int, payload: CourseUpdate):
    """Update the course catalog entry identified by the path."""
    with _command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course(course_id, payload.model_dump(exclude_unset=True))
    return _found(record, "Course")


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int):
    """Delete the course catalog entry when no dependent record uses it."""
    with _command_errors(status.HTTP_409_CONFLICT):
        _found(service.delete_course(course_id), "Course")


@router.get("/offerings/{course_offering_id}", response_model=CourseOfferingResponse)
def get_course_offering(course_offering_id: int):
    """Read one course offering by ID."""
    return _found(service.get_course_offering(course_offering_id), "Course offering")


@router.post("/offerings", response_model=CourseOfferingResponse, status_code=status.HTTP_201_CREATED)
def create_course_offering(payload: CourseOfferingCreate):
    """Create a course offering and return the persisted record."""
    with _command_errors(status.HTTP_409_CONFLICT):
        return service.create_course_offering(payload)


@router.patch("/offerings/{course_offering_id}", response_model=CourseOfferingResponse)
def update_course_offering(course_offering_id: int, payload: CourseOfferingUpdate):
    """Update the course offering identified by the path."""
    with _command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course_offering(course_offering_id, payload.model_dump(exclude_unset=True))
    return _found(record, "Course offering")


@router.delete("/offerings/{course_offering_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_offering(course_offering_id: int):
    """Delete the course offering when no dependent record uses it."""
    with _command_errors(status.HTTP_409_CONFLICT):
        _found(service.delete_course_offering(course_offering_id), "Course offering")


@router.get("/classes/{class_id}", response_model=CourseClassResponse)
def get_course_class(class_id: int):
    """Read one scheduled course class by ID."""
    return _found(service.get_course_class(class_id), "Course class")


@router.post("/classes", response_model=CourseClassResponse, status_code=status.HTTP_201_CREATED)
def create_course_class(payload: CourseClassCreate):
    """Create a scheduled course class and return the persisted record."""
    with _command_errors(status.HTTP_409_CONFLICT):
        return service.create_course_class(payload)


@router.patch("/classes/{class_id}", response_model=CourseClassResponse)
def update_course_class(class_id: int, payload: CourseClassUpdate):
    """Update the scheduled course class identified by the path."""
    with _command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_course_class(class_id, payload.model_dump(exclude_unset=True))
    return _found(record, "Course class")


@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_class(class_id: int):
    """Delete the scheduled course class when no dependent record uses it."""
    with _command_errors(status.HTTP_409_CONFLICT):
        _found(service.delete_course_class(class_id), "Course class")


@router.get("/lecturer-participations/{participation_id}", response_model=LecturerCourseParticipationResponse)
def get_lecturer_course_participation(participation_id: int):
    """Read one lecturer-course participation by ID."""
    return _found(service.get_lecturer_course_participation(participation_id), "Lecturer-course participation")


@router.post(
    "/lecturer-participations",
    response_model=LecturerCourseParticipationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lecturer_course_participation(payload: LecturerCourseParticipationCreate):
    """Add all listed courses atomically. The returned ID belongs to the first pair."""
    with _command_errors(status.HTTP_409_CONFLICT):
        return service.create_lecturer_course_participation(payload)


@router.patch("/lecturer-participations/{participation_id}", response_model=LecturerCourseParticipationResponse)
def update_lecturer_course_participation(participation_id: int, payload: LecturerCourseParticipationCreate):
    """Update the lecturer-course participation identified by the path."""
    with _command_errors(status.HTTP_400_BAD_REQUEST):
        record = service.update_lecturer_course_participation(
            participation_id, payload.model_dump(exclude_unset=True),
        )
    return _found(record, "Lecturer-course participation")


@router.delete("/lecturer-participations/{participation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecturer_course_participation(participation_id: int):
    """Delete the lecturer-course participation when no dependent record uses it."""
    with _command_errors(status.HTTP_409_CONFLICT):
        _found(service.delete_lecturer_course_participation(participation_id), "Lecturer-course participation")


@router.get("/terms/{term_id}", response_model=TermBase)
def get_term(term_id: int):
    """Read the academic year and semester for a term."""
    return _found(service.get_term(term_id), "Term")
