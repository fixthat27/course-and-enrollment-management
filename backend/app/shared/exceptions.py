from contextlib import contextmanager

import pyodbc

from app.shared.database.errors import is_reference_or_check_violation, is_unique_violation


class AppError(Exception):
    """Base application error."""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class CommandError(ValueError):
    """A write command violates a domain or database constraint."""

    def __init__(self, message, code="VALIDATION_ERROR", status_code=422):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@contextmanager
def integrity_errors(duplicate: str = "Record already exists", *, deleting: bool = False, code="DUPLICATE_RESOURCE"):
    """Translate SQL Server constraint failures without exposing the driver's SQL message."""
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise CommandError(duplicate, code, 409) from exc
        if is_reference_or_check_violation(exc):
            if deleting:
                raise CommandError("Cannot delete a record that is still in use", "RESOURCE_IN_USE", 409) from exc
            if "CHECK" in str(exc).upper():
                raise CommandError("A field violates a database constraint") from exc
            raise CommandError("Referenced record not found", "RESOURCE_NOT_FOUND", 404) from exc
        raise
