"""Two-phase student registration and atomic enrollment creation."""

from contextlib import closing, contextmanager
from functools import wraps
import logging

import pyodbc

from app.core.exceptions import AppError
from app.database.connection import get_connection
from app.database.errors import is_reference_or_check_violation, is_unique_violation
from app.database.transaction import transaction
from app.modules.registration import repository

logger = logging.getLogger(__name__)


class RegistrationError(AppError):
    def __init__(self, code, message, status_code, **details):
        super().__init__(message, status_code)
        self.code = code
        self.details = details


def require_active_student(account):
    if account is None:
        raise RegistrationError("UNAUTHENTICATED", "Authentication is required.", 401)
    if account["status"].casefold() != "active":
        raise RegistrationError("ACCOUNT_SUSPENDED", "Account is not active.", 403)
    if account["role"].casefold() != "student":
        raise RegistrationError("FORBIDDEN", "Student role is required.", 403)


def _check_student(cursor, student_id, *, write=False):
    # The account may have changed since the HTTP dependency authenticated it.
    require_active_student(repository.get_account(cursor, student_id))
    profile = repository.get_student_profile(cursor, student_id, write=write)
    if not profile or not profile["student_code"].strip() or profile["conflicting_profile"]:
        raise RegistrationError("FORBIDDEN", "A valid student profile is required.", 403)


@contextmanager
def _student_write(student_id):
    with transaction() as connection, closing(connection.cursor()) as cursor:
        _check_student(cursor, student_id, write=True)
        yield cursor


def _retry_deadlocks(operation):
    @wraps(operation)
    def run(*args, **kwargs):
        for attempt in range(3):
            try:
                return operation(*args, **kwargs)
            except pyodbc.Error as exc:
                if attempt == 2 or not exc.args or exc.args[0] != "40001":
                    raise

    return run


@contextmanager
def _duplicate_selection(code, message):
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise RegistrationError(code, message, 409) from exc
        raise


def _not_found(resource):
    return RegistrationError("RESOURCE_NOT_FOUND", f"{resource} was not found.", 404)


def _integrity_error(reason, course_request_id):
    logger.error("Registration integrity check failed for course request %s: %s", course_request_id, reason)
    return RegistrationError("DATA_INTEGRITY_ERROR", "Registration records are inconsistent.", 500)


def _check_offering_eligibility(offering):
    if offering["course_status"] != "Active":
        raise RegistrationError("COURSE_INACTIVE", "Course is inactive.", 409)
    if offering["offering_status"] != "Open":
        raise RegistrationError("OFFERING_CLOSED", "Offering is closed for registration.", 409)


def _check_selected(request):
    if request["status"] != "Selected":
        raise RegistrationError("REQUEST_LOCKED", "Only selected requests can be changed.", 409)


def _check_lock_timestamps(request, course_request_id):
    if request["selected_at"] is None or request["locked_at"] is not None:
        raise _integrity_error("Selected request has invalid timestamps", course_request_id)


def _owned_course_request(cursor, student_id, request_id):
    request = repository.get_owned_course_request(cursor, student_id, request_id)
    if request is None:
        raise _not_found("Course request")
    return request


def _validate_progress(row):
    course_request_id = row["course_request_id"]
    if row["class_request_count"] > 1:
        raise _integrity_error("Multiple class requests for one course request", course_request_id)
    if row["class_request_id"] is not None and (
        row["class_student_id"] != row["student_id"]
        or row["class_offering_id"] != row["offering_id"]
        or row["course_request_status"] != "Locked"
    ):
        raise _integrity_error("Class request does not match a locked parent", course_request_id)

    if row["conflicting_enrollment"] or (
        row["enrollment_id"] is not None and row["class_request_status"] != "Locked"
    ):
        raise _integrity_error("Enrollment does not match a locked class request", course_request_id)

    if row["class_request_status"] == "Locked" and row["enrollment_id"] is None:
        raise _integrity_error("Locked class request has no enrollment", course_request_id)


@_retry_deadlocks
def _list_requests(student_id, filters, *, classes=False):
    # The connection retains shared locks through the count and page reads.
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        _check_student(cursor, student_id)
        result = repository.list_requests(cursor, student_id, filters, classes=classes)
        for row in result["items"]:
            _validate_progress(row)
            if classes:
                row["id"] = row["class_request_id"]
                row["status"] = row["class_request_status"]
            else:
                row["status"] = row["course_request_status"]
                row["selected_at"] = row["course_selected_at"]
                row["locked_at"] = row["course_locked_at"]
        return result


def list_course_requests(student_id, filters):
    return _list_requests(student_id, filters)


def list_class_requests(student_id, filters):
    return _list_requests(student_id, filters, classes=True)


@_retry_deadlocks
def create_course_request(student_id, offering_id):
    with _student_write(student_id) as cursor:
        offering = repository.get_offering(cursor, offering_id)
        if offering is None:
            raise RegistrationError("OFFERING_NOT_FOUND", "Offering was not found.", 404)
        if repository.course_request_exists(cursor, student_id, offering_id):
            raise RegistrationError("COURSE_ALREADY_SELECTED", "Course is already selected.", 409)
        _check_offering_eligibility(offering)
        with _duplicate_selection("COURSE_ALREADY_SELECTED", "Course is already selected."):
            return repository.insert_course_request(cursor, student_id, offering_id)


@contextmanager
def _delete_request():
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_reference_or_check_violation(exc):
            raise RegistrationError("RESOURCE_IN_USE", "Request is referenced by another record.", 409) from exc
        raise


@_retry_deadlocks
def delete_course_request(student_id, request_id):
    with _student_write(student_id) as cursor:
        request = _owned_course_request(cursor, student_id, request_id)
        _check_selected(request)
        if request["locked_at"] is not None or repository.course_request_has_dependents(cursor, request_id):
            raise _integrity_error("Selected course request has a lock timestamp or dependents", request_id)
        with _delete_request():
            if not repository.delete_course_request(cursor, request_id):
                raise _integrity_error("Course request changed during removal", request_id)


@_retry_deadlocks
def lock_course_requests(student_id, term_id):
    with _student_write(student_id) as cursor:
        if not repository.term_exists(cursor, term_id):
            raise _not_found("Term")
        requests = repository.get_selected_course_requests(cursor, student_id, term_id)
        for request in requests:
            _check_lock_timestamps(request, request["id"])
            if request["has_dependents"]:
                raise _integrity_error("Selected course request has dependents", request["id"])
            _check_offering_eligibility(request)
        locked_ids = repository.lock_selected_course_requests(cursor, student_id, term_id) if requests else []
        if locked_ids != [request["id"] for request in requests]:
            logger.error("Selected course requests changed while locking term %s for student %s", term_id, student_id)
            raise RegistrationError("DATA_INTEGRITY_ERROR", "Registration records are inconsistent.", 500)
        return {"term_id": term_id, "locked_count": len(locked_ids), "locked_request_ids": locked_ids}


def _class_request(cursor, course_request, request_id=None):
    course_request_id = course_request["id"]
    request = repository.get_class_request(cursor, course_request_id, request_id)
    if request is None:
        return None
    if request["has_sibling"]:
        raise _integrity_error("Multiple class requests for the same course request", course_request_id)
    if request["student_id"] != course_request["student_id"]:
        raise _integrity_error("Class request student differs from its parent", course_request_id)
    return request


def _existing_enrollment(cursor, course_request_id, request):
    request_id = request["id"] if request is not None else None
    enrollments = repository.get_enrollments_for_requests(cursor, course_request_id, request_id)
    if enrollments:
        enrollment = enrollments[0]
        if (
            len(enrollments) != 1
            or request is None
            or request["status"] != "Locked"
            or request["locked_at"] is None
            or enrollment["course_request_id"] != course_request_id
            or enrollment["class_request_id"] != request_id
        ):
            raise _integrity_error("Enrollment does not match a locked class request", course_request_id)
        return enrollment
    if request is not None and request["status"] == "Locked":
        raise _integrity_error("Locked class request has no enrollment", course_request_id)
    return None


def _owned_class_context(cursor, student_id, request_id):
    course_request = repository.get_course_request_for_class(cursor, student_id, request_id)
    if course_request is None:
        raise _not_found("Class request")
    request = _class_request(cursor, course_request, request_id)
    if request is None:
        raise _integrity_error("Class request changed during registration", course_request["id"])
    return course_request, request


def _check_class_offering(class_row, course_request, *, existing=False):
    if class_row is None or class_row["offering_id"] != course_request["offering_id"]:
        if existing:
            raise _integrity_error("Stored class does not belong to the parent offering", course_request["id"])
        if class_row is None:
            raise _not_found("Class")
        raise RegistrationError("CLASS_OFFERING_MISMATCH", "Class is not in the selected offering.", 409)


def _check_class_availability(cursor, class_row):
    if class_row["status"] != "Open":
        raise RegistrationError("CLASS_CLOSED", "Class is closed for registration.", 409)
    class_id = class_row["id"]
    occupied, dropped = repository.count_class_enrollments(cursor, class_id)
    if occupied >= class_row["capacity"]:
        raise RegistrationError("CLASS_FULL", "Class is full.", 409, class_id=class_id)
    if occupied + dropped >= class_row["capacity"]:
        # The team has not decided whether a Dropped enrollment frees a seat.
        logger.warning("Capacity for class %s depends on how Dropped enrollments are counted", class_id)
        raise RegistrationError("INTERNAL_ERROR", "Class capacity could not be verified.", 500)


def _parent_offering(cursor, course_request):
    offering = repository.get_offering(cursor, course_request["offering_id"])
    if offering is None:
        raise _integrity_error("Parent offering is missing", course_request["id"])
    return offering


def _get_selected_class_context(cursor, student_id, request_id):
    course_request, request = _owned_class_context(cursor, student_id, request_id)
    _check_selected(request)
    if course_request["status"] != "Locked" or request["locked_at"] is not None:
        raise _integrity_error("Selected class request has invalid state", course_request["id"])
    _existing_enrollment(cursor, course_request["id"], request)
    return course_request, request


@_retry_deadlocks
def create_class_request(student_id, course_request_id, class_id):
    with _student_write(student_id) as cursor:
        course_request = _owned_course_request(cursor, student_id, course_request_id)
        if course_request["status"] != "Locked":
            raise RegistrationError("COURSE_REQUEST_NOT_LOCKED", "Lock the course request first.", 409)
        request = _class_request(cursor, course_request)
        if request is not None:
            _check_class_offering(repository.get_class(cursor, request["class_id"]), course_request, existing=True)
        _existing_enrollment(cursor, course_request_id, request)
        if request is not None:
            raise RegistrationError("CLASS_ALREADY_SELECTED", "Course request already has a class selection.", 409)

        _check_offering_eligibility(_parent_offering(cursor, course_request))
        class_row = repository.get_class(cursor, class_id)
        _check_class_offering(class_row, course_request)
        _check_class_availability(cursor, class_row)
        with _duplicate_selection("CLASS_ALREADY_SELECTED", "Class is already selected."):
            return repository.insert_class_request(cursor, course_request_id, student_id, class_id)


@_retry_deadlocks
def replace_class_request(student_id, request_id, class_id):
    with _student_write(student_id) as cursor:
        course_request, request = _get_selected_class_context(cursor, student_id, request_id)
        _check_offering_eligibility(_parent_offering(cursor, course_request))
        # Replacement can touch two class rows. Acquire them in ID order.
        classes = {
            target: repository.get_class(cursor, target)
            for target in sorted({request["class_id"], class_id})
        }
        _check_class_offering(classes[request["class_id"]], course_request, existing=True)
        _check_class_offering(classes[class_id], course_request)
        _check_class_availability(cursor, classes[class_id])
        with _duplicate_selection("CLASS_ALREADY_SELECTED", "Class is already selected."):
            updated = repository.replace_class_request(cursor, request_id, class_id)
        if updated is None:
            raise _integrity_error("Class request changed during replacement", course_request["id"])
        return updated


@_retry_deadlocks
def delete_class_request(student_id, request_id):
    with _student_write(student_id) as cursor:
        course_request, request = _get_selected_class_context(cursor, student_id, request_id)
        class_row = repository.get_class(cursor, request["class_id"])
        _check_class_offering(class_row, course_request, existing=True)
        with _delete_request():
            if not repository.delete_class_request(cursor, request_id):
                raise _integrity_error("Class request changed during removal", course_request["id"])


@_retry_deadlocks
def lock_class_request(student_id, request_id):
    with _student_write(student_id) as cursor:
        course_request, request = _owned_class_context(cursor, student_id, request_id)
        if course_request["status"] != "Locked":
            raise _integrity_error("Class request belongs to an unlocked course request", course_request["id"])

        offering = _parent_offering(cursor, course_request)
        class_row = repository.get_class(cursor, request["class_id"])
        _check_class_offering(class_row, course_request, existing=True)
        enrollment = _existing_enrollment(cursor, course_request["id"], request)
        if enrollment is not None:
            return {"class_request": request, "enrollment": enrollment}

        _check_selected(request)
        _check_lock_timestamps(request, course_request["id"])
        _check_offering_eligibility(offering)
        _check_class_availability(cursor, class_row)
        locked = repository.lock_class_request(cursor, request_id)
        if locked is None:
            raise _integrity_error("Class request changed during locking", course_request["id"])
        enrollment = repository.insert_enrollment(cursor, course_request["id"], request_id)
        if enrollment is None:
            raise _integrity_error("Enrollment insert did not return a record", course_request["id"])
        return {"class_request": locked, "enrollment": enrollment}
