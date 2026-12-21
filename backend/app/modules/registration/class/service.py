from app.modules.courses.offerings.repository import get_course_offering_by_id
from . import repository as feature_repository
from app.modules.registration import repository
from app.modules.registration.exceptions import (
    RegistrationError,
    delete_guard,
    duplicate_selection,
    integrity_error,
    not_found,
)
from app.modules.registration.service import (
    check_class_availability,
    existing_enrollment,
    list_request_progress,
    owned_course_request,
    parent_offering,
    read_class_request,
    selected_class_context,
    student_write,
)
from app.modules.registration.validations import check_class_offering, check_offering_eligibility
from app.shared.database.transaction import retry_deadlocks


def list_class_requests(student_id, filters):
    return list_request_progress(student_id, filters, classes=True)


@retry_deadlocks
def create_class_request(student_id, course_request_id, class_id):
    with student_write(student_id) as cursor:
        course_request = owned_course_request(cursor, student_id, course_request_id)
        if course_request["status"] != "Locked":
            raise RegistrationError("COURSE_REQUEST_NOT_LOCKED", "Lock the course request first.", 409)
        request = read_class_request(cursor, course_request)
        if request is not None:
            check_class_offering(repository.get_class(cursor, request["class_id"]), course_request, existing=True)
        existing_enrollment(cursor, course_request_id, request)
        if request is not None:
            raise RegistrationError("CLASS_ALREADY_SELECTED", "Course request already has a class selection.", 409)

        check_offering_eligibility(parent_offering(cursor, course_request))
        class_row = repository.get_class(cursor, class_id)
        check_class_offering(class_row, course_request)
        check_class_availability(cursor, class_row)
        with duplicate_selection("CLASS_ALREADY_SELECTED", "Class is already selected."):
            return feature_repository.insert_class_request(cursor, course_request_id, student_id, class_id)


@retry_deadlocks
def replace_class_request(student_id, request_id, class_id):
    with student_write(student_id) as cursor:
        course_request, request = selected_class_context(cursor, student_id, request_id)
        check_offering_eligibility(parent_offering(cursor, course_request))
        # Replacement can touch two class rows. Acquire them in ID order.
        classes = {
            target: repository.get_class(cursor, target)
            for target in sorted({request["class_id"], class_id})
        }
        check_class_offering(classes[request["class_id"]], course_request, existing=True)
        check_class_offering(classes[class_id], course_request)
        check_class_availability(cursor, classes[class_id])
        with duplicate_selection("CLASS_ALREADY_SELECTED", "Class is already selected."):
            updated = feature_repository.replace_class_request(cursor, request_id, class_id)
        if updated is None:
            raise integrity_error("Class request changed during replacement", course_request["id"])
        return updated


@retry_deadlocks
def delete_class_request(student_id, request_id):
    with student_write(student_id) as cursor:
        course_request, request = selected_class_context(cursor, student_id, request_id)
        class_row = repository.get_class(cursor, request["class_id"])
        check_class_offering(class_row, course_request, existing=True)
        with delete_guard():
            if not feature_repository.delete_class_request(cursor, request_id):
                raise integrity_error("Class request changed during removal", course_request["id"])


def list_offering_classes(offering_id, user, limit, offset):
    """Distinguish missing offerings from a valid empty schedule."""
    if get_course_offering_by_id(offering_id) is None:
        raise not_found("Offering")
    return feature_repository.offering_class_page(offering_id, user["role"].casefold() == "manager", limit, offset)
