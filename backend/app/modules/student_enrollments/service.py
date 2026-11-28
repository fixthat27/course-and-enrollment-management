from app.core.exceptions import ForbiddenError, NotFoundError
from app.modules.student_enrollments import repository
from app.modules.student_enrollments.schemas import (
    MyEnrollmentFilterQuery,
    StudentEnrollmentFilterQuery,
)


def _role_of(user: dict) -> str:
    # Users.role allows both 'Student' and 'STUDENT' (CK_Users_Role), so normalize it
    return str(user.get("role") or "").capitalize()


def list_enrollments(filters: StudentEnrollmentFilterQuery, current_user: dict) -> list[dict]:
    """Managers see every enrollment; lecturers only see enrollments in classes they teach."""
    role = _role_of(current_user)

    if role == "Manager":
        lecturer_id = None
    elif role == "Lecturer":
        lecturer_id = current_user["id"]
    else:
        raise ForbiddenError("Only managers and lecturers can list student enrollments")

    return repository.get_enrollments(
        student_id=filters.student_id,
        class_id=filters.class_id,
        course_id=filters.course_id,
        term_id=filters.term_id,
        status=filters.status,
        lecturer_id=lecturer_id,
        limit=filters.limit,
        offset=filters.offset,
    )


def list_my_enrollments(filters: MyEnrollmentFilterQuery, current_user: dict) -> list[dict]:
    """A student's own enrollments. Students.id shares its value with Users.id."""
    if _role_of(current_user) != "Student":
        raise ForbiddenError("Only students have their own enrollments")

    return repository.get_enrollments(
        student_id=current_user["id"],
        term_id=filters.term_id,
        status=filters.status,
        limit=filters.limit,
        offset=filters.offset,
    )


def get_enrollment(enrollment_id: int, current_user: dict) -> dict:
    enrollment = repository.get_enrollment_by_id(enrollment_id)
    if enrollment is None:
        raise NotFoundError(f"Student enrollment with ID {enrollment_id} was not found")

    role = _role_of(current_user)
    user_id = current_user["id"]

    allowed = (
        role == "Manager"
        or (role == "Lecturer" and enrollment["lecturer_id"] == user_id)
        or (role == "Student" and enrollment["student_id"] == user_id)
    )
    if not allowed:
        raise ForbiddenError("You do not have permission to view this enrollment")

    return enrollment
