from . import repository
from app.modules.registration.service import consistent_student_records
from app.shared.database.transaction import retry_deadlocks


@retry_deadlocks
def list_schedule(student_id, filters):
    with consistent_student_records(student_id):
        return repository.schedule_page(student_id, filters.term_id, filters.limit, filters.offset)
