from fastapi import APIRouter

from . import service
from .schemas import TermBase
from app.shared.http import require_found


router = APIRouter(prefix="/courses/terms", tags=["Terms"])


@router.get("/{term_id}", response_model=TermBase)
def get_term(term_id: int):
    """Read the academic year and semester for a term."""
    return require_found(service.get_term(term_id), "Term")
