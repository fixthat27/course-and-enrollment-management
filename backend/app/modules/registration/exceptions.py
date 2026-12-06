from contextlib import contextmanager
import logging

import pyodbc

from app.shared.database.errors import is_reference_or_check_violation, is_unique_violation
from app.shared.exceptions import AppError


logger = logging.getLogger(__name__)


class RegistrationError(AppError):
    def __init__(self, code, message, status_code, **details):
        super().__init__(message, status_code)
        self.code = code
        self.details = details


@contextmanager
def duplicate_selection(code, message):
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise RegistrationError(code, message, 409) from exc
        raise


def not_found(resource):
    return RegistrationError("RESOURCE_NOT_FOUND", f"{resource} was not found.", 404)


def integrity_error(reason, course_request_id):
    logger.error("Registration integrity check failed for course request %s: %s", course_request_id, reason)
    return RegistrationError("DATA_INTEGRITY_ERROR", "Registration records are inconsistent.", 500)


@contextmanager
def delete_guard():
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_reference_or_check_violation(exc):
            raise RegistrationError("RESOURCE_IN_USE", "Request is referenced by another record.", 409) from exc
        raise
