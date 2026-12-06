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


@contextmanager
def integrity_errors(duplicate: str = "Record already exists", *, deleting: bool = False):
    """Translate SQL Server constraint failures without exposing the driver's SQL message."""
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise CommandError(duplicate) from exc
        if deleting and is_reference_or_check_violation(exc):
            raise CommandError("Cannot delete a record that is still in use") from exc
        raise CommandError("A referenced record is missing or a database constraint was violated") from exc
