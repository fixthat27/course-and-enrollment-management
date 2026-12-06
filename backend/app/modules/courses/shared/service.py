"""Payload validation and constraint translation shared by course services."""

from contextlib import contextmanager

import pyodbc
from pydantic import BaseModel

from app.database.errors import is_reference_or_check_violation, is_unique_violation


def validated_payload(model: type[BaseModel], data, *, patch: bool = False) -> dict:
    """Validate direct service calls as well as HTTP payloads; keep omitted PATCH fields out."""
    values = model.model_validate(data).model_dump(exclude_unset=patch)
    if patch and not values:
        raise ValueError("No fields provided for update")
    return values


@contextmanager
def integrity_errors(duplicate: str = "Record already exists", *, deleting: bool = False):
    """Translate SQL Server constraint failures without exposing the driver's SQL message."""
    try:
        yield
    except pyodbc.IntegrityError as exc:
        if is_unique_violation(exc):
            raise ValueError(duplicate) from exc
        if deleting and is_reference_or_check_violation(exc):
            raise ValueError("Cannot delete a record that is still in use") from exc
        raise ValueError("A referenced record is missing or a database constraint was violated") from exc
