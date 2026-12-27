from contextlib import contextmanager
import logging

import pyodbc

from . import repository as feature_repository
from app.modules.registration import repository
from app.modules.registration.exceptions import RegistrationError, integrity_error
from app.modules.registration.service import (
    check_class_availability,
    check_schedule,
    existing_enrollment,
    owned_class_context,
    parent_offering,
    student_write,
)
from app.modules.registration.validations import (
    MAX_TERM_CREDITS,
    check_class_offering,
    check_lock_timestamps,
    check_offering_eligibility,
    check_selected,
)
from app.shared.database.transaction import retry_deadlocks


logger = logging.getLogger(__name__)


# Errors raised by dbo.sp_LockCourseRequestsByTerm.
_COURSE_LOCK_ERRORS = {
    51201: ("RESOURCE_NOT_FOUND", "Student was not found.", 404),
    51202: ("RESOURCE_NOT_FOUND", "Term was not found.", 404),
    51203: ("DATA_INTEGRITY_ERROR", "Registration records are inconsistent.", 500),
    51204: ("COURSE_INACTIVE", "Course is inactive.", 409),
    51205: ("OFFERING_CLOSED", "Offering is closed for registration.", 409),
    51206: ("CREDIT_LIMIT_EXCEEDED", f"A term allows at most {MAX_TERM_CREDITS} credits.", 409),
}


@contextmanager
def _course_lock_errors(student_id, term_id):
    try:
        yield
    except pyodbc.Error as exc:
        for number, (code, message, status) in _COURSE_LOCK_ERRORS.items():
            if f"({number})" in str(exc):
                if status == 500:
                    logger.error("Selected course request has dependents for student %s in term %s", student_id, term_id)
                raise RegistrationError(code, message, status) from exc
        raise


@retry_deadlocks
def lock_course_requests(student_id, term_id):
    """Confirm one student's term selection as a whole. The procedure rechecks every rule."""
    with student_write(student_id) as cursor:
        with _course_lock_errors(student_id, term_id):
            locked_ids = feature_repository.lock_course_requests_by_term(cursor, student_id, term_id)
        return {"term_id": term_id, "locked_count": len(locked_ids), "locked_request_ids": locked_ids}


@retry_deadlocks
def lock_class_request(student_id, request_id):
    with student_write(student_id) as cursor:
        course_request, request = owned_class_context(cursor, student_id, request_id)
        if course_request["status"] != "Locked":
            raise integrity_error("Class request belongs to an unlocked course request", course_request["id"])

        offering = parent_offering(cursor, course_request)
        class_row = repository.get_class(cursor, request["class_id"])
        check_class_offering(class_row, course_request, existing=True)
        enrollment = existing_enrollment(cursor, course_request["id"], request)
        if enrollment is not None:
            return {"class_request": request, "enrollment": enrollment}

        check_selected(request)
        check_lock_timestamps(request, course_request["id"])
        check_offering_eligibility(offering)
        check_class_availability(cursor, class_row)
        check_schedule(cursor, student_id, offering, class_row, request_id, include_drafts=False)
        locked = feature_repository.lock_class_request(cursor, request_id)
        if locked is None:
            raise integrity_error("Class request changed during locking", course_request["id"])
        enrollment = feature_repository.insert_enrollment(cursor, course_request["id"], request_id)
        if enrollment is None:
            raise integrity_error("Enrollment insert did not return a record", course_request["id"])
        return {"class_request": locked, "enrollment": enrollment}
