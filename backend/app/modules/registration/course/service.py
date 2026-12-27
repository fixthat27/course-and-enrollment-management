from . import repository as feature_repository
from app.modules.registration import repository
from app.modules.registration.exceptions import (
    RegistrationError,
    delete_guard,
    duplicate_selection,
    integrity_error,
)
from app.modules.registration.service import (
    list_request_progress,
    require_window,
    parent_offering,
    owned_course_request,
    student_write,
)
from app.modules.registration.validations import check_credit_limit, check_offering_eligibility, check_selected
from app.shared.database.transaction import retry_deadlocks


def list_course_requests(student_id, filters):
    return list_request_progress(student_id, filters)


@retry_deadlocks
def create_course_request(student_id, offering_id):
    with student_write(student_id) as cursor:
        offering = repository.get_offering(cursor, offering_id)
        if offering is None:
            raise RegistrationError("OFFERING_NOT_FOUND", "Offering was not found.", 404)
        require_window(cursor, offering, "course")
        if feature_repository.course_request_exists(cursor, student_id, offering_id):
            raise RegistrationError("COURSE_ALREADY_SELECTED", "Course is already selected.", 409)
        check_offering_eligibility(offering)
        check_credit_limit(
            repository.student_term_credits(cursor, student_id, offering["term_id"]), offering["credits"],
        )
        require_window(cursor, offering, "course")
        with duplicate_selection("COURSE_ALREADY_SELECTED", "Course is already selected."):
            return feature_repository.insert_course_request(cursor, student_id, offering_id)


@retry_deadlocks
def delete_course_request(student_id, request_id):
    with student_write(student_id) as cursor:
        request = owned_course_request(cursor, student_id, request_id)
        offering = parent_offering(cursor, request)
        require_window(cursor, offering, "course")
        check_selected(request)
        if request["locked_at"] is not None or feature_repository.course_request_has_dependents(cursor, request_id):
            raise integrity_error("Selected course request has a lock timestamp or dependents", request_id)
        require_window(cursor, offering, "course")
        with delete_guard():
            if not feature_repository.delete_course_request(cursor, request_id):
                raise integrity_error("Course request changed during removal", request_id)
