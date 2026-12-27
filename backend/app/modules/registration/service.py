from contextlib import closing, contextmanager

from app.modules.registration import repository
from app.modules.registration.exceptions import RegistrationError, integrity_error, not_found
from app.modules.registration.validations import (
    check_selected,
    require_active_student,
    require_open_class,
    validate_capacity,
    validate_child_request,
    validate_progress,
    validate_student_profile,
    validated_enrollment,
)
from app.shared.database.connection import get_connection
from app.shared.database.transaction import retry_deadlocks, transaction_cursor


def _check_student(cursor, student_id, *, write=False):
    # The account may have changed since the HTTP dependency authenticated it.
    require_active_student(repository.get_account(cursor, student_id))
    profile = repository.get_student_profile(cursor, student_id, write=write)
    validate_student_profile(profile)


@contextmanager
def student_write(student_id):
    """Serialize writes for this student before locking a request or class row."""
    with transaction_cursor() as cursor:
        _check_student(cursor, student_id, write=True)
        yield cursor


@contextmanager
def consistent_student_records(student_id):
    """Hold the student row while reading official records, and refuse to serve broken links.

    Registration writes take the same row exclusively, so none can commit between the check and the read.
    """
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        _check_student(cursor, student_id)
        course_request_id = repository.inconsistent_enrollment_link(cursor, student_id)
        if course_request_id is not None:
            raise integrity_error("Official enrollment links are inconsistent", course_request_id)
        yield


def owned_course_request(cursor, student_id, request_id):
    request = repository.get_owned_course_request(cursor, student_id, request_id)
    if request is None:
        raise not_found("Course request")
    return request


@retry_deadlocks
def list_request_progress(student_id, filters, *, classes=False):
    # The connection retains shared locks through the count and page reads.
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        _check_student(cursor, student_id)
        result = repository.list_requests(cursor, student_id, filters, classes=classes)
        if not classes:
            # The whole term counts, regardless of the search text and page.
            result["term_credits"] = None if filters.term_id is None else repository.student_term_credits(
                cursor, student_id, filters.term_id)
        for row in result["items"]:
            validate_progress(row)
            if classes:
                row["id"] = row["class_request_id"]
                row["status"] = row["class_request_status"]
            else:
                row["status"] = row["course_request_status"]
                row["selected_at"] = row["course_selected_at"]
                row["locked_at"] = row["course_locked_at"]
        return result


def read_class_request(cursor, course_request, request_id=None):
    course_request_id = course_request["id"]
    request = repository.get_class_request(cursor, course_request_id, request_id)
    return validate_child_request(course_request, request)


def existing_enrollment(cursor, course_request_id, request):
    request_id = request["id"] if request is not None else None
    enrollments = repository.get_enrollments_for_requests(cursor, course_request_id, request_id)
    return validated_enrollment(course_request_id, request, enrollments)


def owned_class_context(cursor, student_id, request_id):
    course_request = repository.get_course_request_for_class(cursor, student_id, request_id)
    if course_request is None:
        raise not_found("Class request")
    request = read_class_request(cursor, course_request, request_id)
    if request is None:
        raise integrity_error("Class request changed during registration", course_request["id"])
    return course_request, request


def check_class_availability(cursor, class_row):
    require_open_class(class_row)
    validate_capacity(class_row, repository.count_class_enrollments(cursor, class_row["id"]))


def parent_offering(cursor, course_request):
    offering = repository.get_offering(cursor, course_request["offering_id"])
    if offering is None:
        raise integrity_error("Parent offering is missing", course_request["id"])
    return offering


def selected_class_context(cursor, student_id, request_id):
    course_request, request = owned_class_context(cursor, student_id, request_id)
    offering = parent_offering(cursor, course_request)
    require_window(cursor, offering, "class")
    check_selected(request)
    if course_request["status"] != "Locked" or request["locked_at"] is not None:
        raise integrity_error("Selected class request has invalid state", course_request["id"])
    existing_enrollment(cursor, course_request["id"], request)
    return course_request, request, offering


def require_window(cursor, offering, phase):
    if not repository.window_open(cursor, offering["term_id"], phase):
        raise RegistrationError("REGISTRATION_CLOSED", "Registration is closed.", 409)


def check_schedule(cursor, student_id, offering, target, exclude_id=0, *, include_drafts=True):
    if any(target.get(k) is None for k in ("day_of_week", "start_time", "end_time")):
        raise RegistrationError("SCHEDULE_CONFLICT", "Class schedule is incomplete.", 409)
    if repository.has_schedule_conflict(cursor, student_id, offering["term_id"], target, exclude_id, include_drafts):
        raise RegistrationError("SCHEDULE_CONFLICT", "Class overlaps another selection in this term.", 409)
