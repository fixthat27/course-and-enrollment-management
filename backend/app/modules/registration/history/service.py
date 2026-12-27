from . import repository


def list_history(student_id, filters):
    return repository.history_page(student_id, filters)
