from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from app.shared.exceptions import CommandError

from . import repository


def assignments(lecturer, filters):
    with transaction_cursor() as cursor:
        return repository.assignments(cursor, lecturer, filters)


def require_assignment(row, lecturer):
    if row is None:
        raise CommandError("Resource not found", "RESOURCE_NOT_FOUND", 404)
    if row["lecturer_id"] != lecturer:
        raise CommandError("Class is assigned to another lecturer", "FORBIDDEN", 403)


@retry_deadlocks
def roster(lecturer, class_id, page):
    with transaction_cursor() as cursor:
        require_assignment(repository.class_owner(cursor, class_id), lecturer)
        return repository.roster(cursor, class_id, page)


@retry_deadlocks
def save(lecturer, enrollment_id, patch=None):
    """Serialize PATCH and Complete, holding the assignment through commit."""
    with transaction_cursor() as cursor:
        row = repository.lock_enrollment(cursor, enrollment_id)
        require_assignment(row, lecturer)
        if row["status"] == "Dropped":
            raise CommandError("Cannot grade a dropped enrollment", "ENROLLMENT_DROPPED", 409)
        if row["status"] == "Completed":
            if patch is None:
                return row
            raise CommandError("Grades are final", "ENROLLMENT_COMPLETED", 409)
        if patch is None:
            if any(row[key] is None for key in ("progress_score", "final_score", "letter_grade")):
                raise CommandError("Save both scores first", "GRADE_INCOMPLETE", 409)
            changes = {"status": "Completed"}
        else:
            changes = patch.model_dump(exclude_unset=True)
        return repository.update(cursor, enrollment_id, changes)
