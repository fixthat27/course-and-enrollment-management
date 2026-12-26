from app.shared.exceptions import CommandError
from app.shared.types import MAX_SQL_INT


def active_lecturer_id(rows):
    if len(rows) > 1:
        raise CommandError("Lecturer name matches multiple accounts")
    require_active_lecturer(rows[0] if rows else None)
    return rows[0].id


def require_assignment(eligible):
    if not eligible:
        raise CommandError("Lecturer does not participate in this course", "LECTURER_NOT_PARTICIPATING", 409)


def require_unused_participation(assigned):
    if assigned:
        raise CommandError("Participation is in use by an assigned class", "PARTICIPATION_IN_USE", 409)


def require_active_course(course):
    if course is None:
        raise CommandError("Course not found", "RESOURCE_NOT_FOUND", 404)
    if course.status.casefold() != "active":
        raise CommandError("Only active courses can have new offerings", "COURSE_INACTIVE", 409)


def validate_schedule(start, end):
    if start >= end:
        raise CommandError("end_time must be later than start_time")


def validate_class_enrollments(current, values, lecturer_id, enrollment_count):
    if enrollment_count and lecturer_id != current.lecturer_id:
        raise CommandError("Cannot change the lecturer of a class with enrollments", "CLASS_ASSIGNMENT_LOCKED", 409)
    capacity = values.get("capacity", current.capacity)
    # Every enrollment status occupies a seat, including Dropped and Completed.
    if capacity < current.capacity and capacity < enrollment_count:
        raise CommandError("Capacity cannot be lower than the number of enrollments in the class", "CAPACITY_TOO_SMALL", 409)


def check_schedule(self):
    validate_schedule(self.start_time, self.end_time)
    return self


def check_course_pairs(self):
    """Require a distinct positive SQL integer ID for each submitted title."""
    if len(self.course_id) != len(self.course_name):
        raise ValueError("Provide one course name per course ID")
    seen = set()
    for raw_id in self.course_id:
        if not raw_id.isascii() or not raw_id.isdecimal() or len(raw_id) > 10:
            raise ValueError("Course IDs must be positive SQL Server integers")
        course_id = int(raw_id)
        if not 1 <= course_id <= MAX_SQL_INT:
            raise ValueError("Course IDs must be positive SQL Server integers")
        if course_id in seen:
            raise ValueError("Course IDs must be unique within a participation request")
        seen.add(course_id)
    return self


def require_active_lecturer(account):
    if account is None:
        raise CommandError("Lecturer not found", "RESOURCE_NOT_FOUND", 404)
    if account.status.casefold() != "active":
        raise CommandError("Lecturer is inactive", "LECTURER_INACTIVE", 409)
