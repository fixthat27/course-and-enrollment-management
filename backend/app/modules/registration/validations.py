from app.modules.registration.exceptions import RegistrationError, integrity_error, not_found


MAX_TERM_CREDITS = 25  # sp_LockCourseRequestsByTerm applies the same limit.


def require_active_student(account):
    if account is None:
        raise RegistrationError("UNAUTHENTICATED", "Authentication is required.", 401)
    if account["status"].casefold() != "active":
        raise RegistrationError("ACCOUNT_SUSPENDED", "Account is not active.", 403)
    if account["role"].casefold() != "student":
        raise RegistrationError("FORBIDDEN", "Student role is required.", 403)


def check_offering_eligibility(offering):
    if offering["course_status"] != "Active":
        raise RegistrationError("COURSE_INACTIVE", "Course is inactive.", 409)
    if offering["offering_status"] != "Open":
        raise RegistrationError("OFFERING_CLOSED", "Offering is closed for registration.", 409)


def check_credit_limit(current, added):
    """Apply BR-11 to the term total read under the student lock."""
    if current + added > MAX_TERM_CREDITS:
        raise RegistrationError(
            "CREDIT_LIMIT_EXCEEDED", f"A term allows at most {MAX_TERM_CREDITS} credits.", 409,
            limit=MAX_TERM_CREDITS, term_credits=current, course_credits=added,
        )


def check_selected(request):
    if request["status"] != "Selected":
        raise RegistrationError("REQUEST_LOCKED", "Only selected requests can be changed.", 409)


def check_lock_timestamps(request, course_request_id):
    if request["selected_at"] is None or request["locked_at"] is not None:
        raise integrity_error("Selected request has invalid timestamps", course_request_id)


def validate_progress(row):
    course_request_id = row["course_request_id"]
    if row["class_request_count"] > 1:
        raise integrity_error("Multiple class requests for one course request", course_request_id)
    if row["class_request_id"] is not None and (
        row["class_student_id"] != row["student_id"]
        or row["class_offering_id"] != row["offering_id"]
        or row["course_request_status"] != "Locked"
    ):
        raise integrity_error("Class request does not match a locked parent", course_request_id)

    if row["conflicting_enrollment"] or (
        row["enrollment_id"] is not None and row["class_request_status"] != "Locked"
    ):
        raise integrity_error("Enrollment does not match a locked class request", course_request_id)

    if row["class_request_status"] == "Locked" and row["enrollment_id"] is None:
        raise integrity_error("Locked class request has no enrollment", course_request_id)


def check_class_offering(class_row, course_request, *, existing=False):
    if class_row is None or class_row["offering_id"] != course_request["offering_id"]:
        if existing:
            raise integrity_error("Stored class does not belong to the parent offering", course_request["id"])
        if class_row is None:
            raise not_found("Class")
        raise RegistrationError("CLASS_OFFERING_MISMATCH", "Class is not in the selected offering.", 409)


def validate_student_profile(profile):
    if not profile or not profile["student_code"].strip() or profile["conflicting_profile"]:
        raise RegistrationError("FORBIDDEN", "A valid student profile is required.", 403)


def validate_child_request(course_request, request):
    course_request_id = course_request["id"]
    if request is None:
        return None
    if request["has_sibling"]:
        raise integrity_error("Multiple class requests for the same course request", course_request_id)
    if request["student_id"] != course_request["student_id"]:
        raise integrity_error("Class request student differs from its parent", course_request_id)
    return request


def validated_enrollment(course_request_id, request, enrollments):
    request_id = request["id"] if request is not None else None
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
            raise integrity_error("Enrollment does not match a locked class request", course_request_id)
        return enrollment
    if request is not None and request["status"] == "Locked":
        raise integrity_error("Locked class request has no enrollment", course_request_id)
    return None


def require_open_class(class_row):
    if class_row["status"] != "Open":
        raise RegistrationError("CLASS_CLOSED", "Class is closed for registration.", 409)


def validate_capacity(class_row, occupied):
    # Every enrollment status occupies a seat; Dropped does not free it (team decision 2026-12-08).
    if occupied >= class_row["capacity"]:
        raise RegistrationError("CLASS_FULL", "Class is full.", 409, class_id=class_row["id"])
