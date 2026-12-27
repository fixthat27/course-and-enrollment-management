from . import repository


def list_schedule(student_id, filters):
    return repository.schedule_page(student_id, filters.term_id, filters.limit, filters.offset)
