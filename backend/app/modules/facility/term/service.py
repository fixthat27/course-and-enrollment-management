from . import repository
from .schemas import TermBase, TermUpdate
from app.shared.exceptions import integrity_errors
from app.shared.validations import validated_payload


def list_terms() -> list[dict]:
    """List academic terms in ID order."""
    return repository.get_all_terms()


def get_term(term_id: int) -> dict | None:
    """Find an academic term by ID."""
    return repository.get_term_by_id(term_id)


def create_term(term_data) -> dict:
    """Create a unique academic year and semester pair."""
    with integrity_errors("Term already exists"):
        return repository.create_term(validated_payload(TermBase, term_data))


def update_term(term_id: int, changes: dict) -> dict | None:
    """Patch the supplied academic year or semester."""
    with integrity_errors("Term already exists"):
        return repository.update_term(term_id, validated_payload(TermUpdate, changes, patch=True))


def delete_term(term_id: int) -> bool:
    """Delete an unreferenced term, returning False for a missing ID."""
    with integrity_errors(deleting=True):
        return repository.delete_term(term_id)


def list_page(limit, offset):
    return repository.list_page(limit, offset)
