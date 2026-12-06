"""Course operations used by the HTTP router and other application services."""

from contextlib import contextmanager

import pyodbc
from pydantic import BaseModel

from app.database.errors import is_reference_or_check_violation, is_unique_violation
from app.modules.courses import repository
from app.modules.courses.schemas import (
    CourseClassCreate, CourseClassUpdate, CourseCreate, CourseOfferingCreate,
    CourseOfferingUpdate, CourseUpdate, LecturerCourseParticipationCreate,
    TermBase, TermUpdate,
)


def _payload(model: type[BaseModel], data, *, patch: bool = False) -> dict:
    """Validate direct service calls as well as HTTP payloads; keep omitted PATCH fields out."""
    values = model.model_validate(data).model_dump(exclude_unset=patch)
    if patch and not values:
        raise ValueError("No fields provided for update")
    return values


@contextmanager
def _integrity_errors(duplicate: str = "Record already exists", *, deleting: bool = False):
    """Translate SQL Server constraint failures without exposing the driver's SQL message."""
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise ValueError(duplicate) from exc
        if deleting and is_reference_or_check_violation(exc):
            raise ValueError("Cannot delete a record that is still in use") from exc
        raise ValueError("A referenced record is missing or a database constraint was violated") from exc


def list_courses(
    q: str | None = None, department_id: int | None = None, lecturer_id: int | None = None,
) -> list[dict]:
    """Find courses by text, department, or lecturer, including courses with no classes."""
    return repository.get_all_courses(q, department_id, lecturer_id)


def get_course(course_id: int) -> dict | None:
    """Return a catalog entry by ID, or None when absent."""
    return repository.get_course_by_id(course_id)


def create_course(course_data) -> dict:
    """Create a course with a unique code and return the persisted catalog entry."""
    values = _payload(CourseCreate, course_data)
    code = values["course_code"]
    if repository.get_course_by_code(code):
        raise ValueError(f"Course code '{code}' already exists")
    with _integrity_errors(f"Course code '{code}' already exists"):
        return repository.create_course(values)


def update_course(course_id: int, changes: dict) -> dict | None:
    """Update only supplied fields; description may be explicitly cleared."""
    values = _payload(CourseUpdate, changes, patch=True)
    if "course_code" in values:
        if repository.get_course_by_id(course_id) is None:
            return None
        other = repository.get_course_by_code(values["course_code"])
        if other and other["id"] != course_id:
            raise ValueError(f"Course code '{values['course_code']}' already exists")
    with _integrity_errors("Course code already exists"):
        return repository.update_course(course_id, values)


def delete_course(course_id: int) -> bool:
    """Delete an unreferenced course, returning False for a missing ID."""
    with _integrity_errors(deleting=True):
        return repository.delete_course(course_id)


def list_terms() -> list[dict]:
    """List academic terms in ID order."""
    return repository.get_all_terms()


def get_term(term_id: int) -> dict | None:
    """Find an academic term by ID."""
    return repository.get_term_by_id(term_id)


def create_term(term_data) -> dict:
    """Create a unique academic year and semester pair."""
    with _integrity_errors("Term already exists"):
        return repository.create_term(_payload(TermBase, term_data))


def update_term(term_id: int, changes: dict) -> dict | None:
    """Patch the supplied academic year or semester."""
    with _integrity_errors("Term already exists"):
        return repository.update_term(term_id, _payload(TermUpdate, changes, patch=True))


def delete_term(term_id: int) -> bool:
    """Delete an unreferenced term, returning False for a missing ID."""
    with _integrity_errors(deleting=True):
        return repository.delete_term(term_id)


def list_course_offerings() -> list[dict]:
    """List course offerings across terms, including closed offerings."""
    return repository.get_all_course_offerings()


def list_offerings_by_term(term_id: int, course_id: int | None = None) -> list[dict]:
    """Read a term's offerings and class counts, optionally for a single course."""
    return repository.get_offerings_by_term(term_id, course_id)


def get_course_offering(course_offering_id: int) -> dict | None:
    """Find an offering by its ID."""
    return repository.get_course_offering_by_id(course_offering_id)


def create_course_offering(course_offering_data) -> dict:
    """Open an active course in a term once."""
    with _integrity_errors("Course already has an offering in this term"):
        return repository.create_course_offering(_payload(CourseOfferingCreate, course_offering_data))


def update_course_offering(course_offering_id: int, changes: dict) -> dict | None:
    """Patch an offering while preserving course and term links used by dependents."""
    values = _payload(CourseOfferingUpdate, changes, patch=True)
    with _integrity_errors("Course already has an offering in this term"):
        return repository.update_course_offering(course_offering_id, values)


def delete_course_offering(course_offering_id: int) -> bool:
    """Delete an unused offering, returning False for a missing ID."""
    with _integrity_errors(deleting=True):
        return repository.delete_course_offering(course_offering_id)


def list_classes_by_offering(offering_id: int) -> list[dict]:
    """Read the weekly class schedule; a known offering may have no classes."""
    if repository.get_course_offering_by_id(offering_id) is None:
        raise ValueError("Course offering not found")
    return repository.get_classes_by_offering_id(offering_id)


def get_course_class(class_id: int) -> dict | None:
    """Find one scheduled class and its assigned lecturer."""
    return repository.get_course_class_by_id(class_id)


def create_course_class(class_data) -> dict:
    """Create a scheduled class with an eligible lecturer."""
    with _integrity_errors("Class code already exists"):
        return repository.create_course_class(_payload(CourseClassCreate, class_data))


def update_course_class(class_id: int, changes: dict) -> dict | None:
    """Patch a class subject to its existing requests, enrollments and assignment."""
    with _integrity_errors("Class code already exists"):
        return repository.update_course_class(class_id, _payload(CourseClassUpdate, changes, patch=True))


def delete_course_class(class_id: int) -> bool:
    """Delete an unreferenced class, returning False for a missing ID."""
    with _integrity_errors(deleting=True):
        return repository.delete_course_class(class_id)


def get_lecturer_course_participation(participation_id: int) -> dict | None:
    """Find the lecturer and course linked by a participation ID."""
    return repository.get_lecturer_course_participation_by_id(participation_id)


def create_lecturer_course_participation(participation_data) -> dict:
    """Register all requested courses atomically, returning the first pair's ID."""
    values = _payload(LecturerCourseParticipationCreate, participation_data)
    with _integrity_errors("Lecturer already participates in this course"):
        return repository.create_lecturer_course_participation(values)


def update_lecturer_course_participation(participation_id: int, changes: dict) -> dict | None:
    """Replace the lecturer-course pair only while the old pair is unused."""
    values = _payload(LecturerCourseParticipationCreate, changes)
    with _integrity_errors("Lecturer already participates in this course"):
        return repository.update_lecturer_course_participation(participation_id, values)


def delete_lecturer_course_participation(participation_id: int) -> bool:
    """Remove an unused relationship, returning False for a missing ID."""
    with _integrity_errors(deleting=True):
        return repository.delete_lecturer_course_participation(participation_id)


def get_courses_by_department(department_name: str) -> list[dict]:
    """Find courses by department name, including inactive courses."""
    return repository.get_courses_by_department(department_name)


def get_course_by_lecturer(lecturer_name: str) -> list[dict]:
    """Find courses through participation, independent of class assignments."""
    return repository.get_course_by_lecturer(lecturer_name)
