from datetime import datetime, timezone

from . import repository
from .schemas import TermBase, TermUpdate
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def get_term(term_id):
    return repository.get_term_by_id(term_id)


@retry_deadlocks
def _save(term_id, changes):
    with integrity_errors("Term already exists"), transaction_cursor() as cursor:
        previous = repository.locked_term(cursor, term_id) if term_id else {}
        if previous is None:
            return None
        values = {key: value.astimezone(timezone.utc).replace(tzinfo=None) if isinstance(value, datetime) else value
                  for key, value in changes.items()}
        effective = {**previous, **values}
        if term_id is None:
            current = repository.current_period(cursor)
            if current and (values["academic_year"], values["semester"]) <= tuple(current):
                raise CommandError("Choose a semester after the current term")
        for name in ("class_reg_start", "class_reg_end"):
            value = values.get(name)
            if value and (value.minute % 15 or value.second or value.microsecond):
                raise CommandError("Class registration times must fall on a quarter hour")
        for phase in ("course", "class"):
            start = effective[f"{phase}_reg_start"]
            end = effective[f"{phase}_reg_end"]
            if (start is None) != (end is None) or (start is not None and end <= start):
                raise CommandError(f"Provide both {phase} boundaries with end after start, or clear both")
        return repository.save_term(cursor, term_id, values)


def create_term(term_data):
    return _save(None, validated_payload(TermBase, term_data))


def update_term(term_id, changes):
    return _save(term_id, validated_payload(TermUpdate, changes, patch=True))


def delete_term(term_id):
    with integrity_errors(deleting=True):
        return repository.delete_term(term_id)


def list_page(limit, offset, sort="academic_year", is_current=None, term=None, archive=None):
    return repository.list_page(limit, offset, sort, is_current, term, archive)
