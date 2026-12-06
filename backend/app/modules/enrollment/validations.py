from app.modules.enrollment.exceptions import ForbiddenError


def _role_of(user: dict) -> str:
    # Users.role allows both 'Student' and 'STUDENT' (CK_Users_Role), so normalize it
    return str(user.get("role") or "").capitalize()


def lecturer_scope(current_user):
    role = _role_of(current_user)

    if role == "Manager":
        lecturer_id = None
    elif role == "Lecturer":
        lecturer_id = current_user["id"]
    else:
        raise ForbiddenError("Only managers and lecturers can list student enrollments")

    return lecturer_id


def require_enrollment_access(enrollment, current_user):
    role = _role_of(current_user)
    user_id = current_user["id"]

    allowed = (
        role == "Manager"
        or (role == "Lecturer" and enrollment["lecturer_id"] == user_id)
        or (role == "Student" and enrollment["student_id"] == user_id)
    )
    if not allowed:
        raise ForbiddenError("You do not have permission to view this enrollment")


def require_student(current_user):
    if _role_of(current_user) != "Student":
        raise ForbiddenError("Only students have their own enrollments")
