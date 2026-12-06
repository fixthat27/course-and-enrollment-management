from .schemas import MyEnrollmentFilterQuery, StudentEnrollmentFilterQuery
from app.modules.enrollment import repository
from app.modules.enrollment.exceptions import NotFoundError
from app.modules.enrollment.validations import (
    lecturer_scope,
    require_enrollment_access,
    require_student,
)


def list_enrollments(filters: StudentEnrollmentFilterQuery, current_user: dict) -> list[dict]:
    """Managers see every enrollment; lecturers only see enrollments in classes they teach."""
    lecturer_id = lecturer_scope(current_user)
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
    require_student(current_user)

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

    require_enrollment_access(enrollment, current_user)
    return enrollment
