import logging

from . import repository as feature_repository
from app.modules.registration import repository
from app.modules.registration.exceptions import RegistrationError, integrity_error, not_found
from app.modules.registration.service import (
    check_class_availability,
    check_schedule,
    existing_enrollment,
    owned_class_context,
    parent_offering,
    student_write,
)
from app.modules.registration.validations import (
    check_class_offering,
    check_lock_timestamps,
    check_offering_eligibility,
    check_selected,
)
from app.shared.database.transaction import retry_deadlocks


logger = logging.getLogger(__name__)


@retry_deadlocks
def lock_course_requests(student_id, term_id):
    with student_write(student_id) as cursor:
        if not feature_repository.term_exists(cursor, term_id):
            raise not_found("Term")
        requests = feature_repository.get_selected_course_requests(cursor, student_id, term_id)
        for request in requests:
            check_lock_timestamps(request, request["id"])
            if request["has_dependents"]:
                raise integrity_error("Selected course request has dependents", request["id"])
            check_offering_eligibility(request)
        locked_ids = feature_repository.lock_selected_course_requests(cursor, student_id, term_id) if requests else []
        if locked_ids != [request["id"] for request in requests]:
            logger.error("Selected course requests changed while locking term %s for student %s", term_id, student_id)
            raise RegistrationError("DATA_INTEGRITY_ERROR", "Registration records are inconsistent.", 500)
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
