"""HTTP error mapping for the existing course routes."""

from contextlib import contextmanager

from fastapi import HTTPException, status


def require_found(record, resource: str):
    """Map a missing record or unsuccessful deletion to the existing 404 response."""
    if record is None or record is False:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"{resource} not found")
    return record


@contextmanager
def command_errors(status_code: int):
    """Keep the existing HTTP error convention for create, patch and delete commands."""
    try:
        yield
    except ValueError as exc:
        raise HTTPException(status_code, detail=str(exc)) from exc
