from typing import Literal

from . import service
from .schemas import TermBase, TermResponse, TermUpdate
from app.shared.http import Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("", "Terms")
manager_router = catalog_router("/manager/terms", "Terms", manager=True)


@router.get("/courses/terms/{term_id}", response_model=TermResponse)
def get_term(term_id: RecordId):
    return require_found(service.get_term(term_id), "Term")


@router.get("/terms", response_model=Page[TermResponse])
@manager_router.get("", response_model=Page[TermResponse])
def list_terms(page: Paging, sort: Literal["academic_year", "semester"] = "academic_year",
               is_current: bool | None = None, term: str | None = None, archive: bool | None = None):
    return service.list_page(*page, sort, is_current, term, archive)


@manager_router.get("/{term_id}", response_model=TermResponse)
def managed_term(term_id: RecordId):
    return require_found(service.get_term(term_id), "Term")


@manager_router.post("", response_model=TermResponse, status_code=201)
def create_term(payload: TermBase):
    return service.create_term(payload)


@manager_router.patch("/{term_id}", response_model=TermResponse)
def update_term(term_id: RecordId, payload: TermUpdate):
    return require_found(service.update_term(term_id, payload), "Term")


@manager_router.delete("/{term_id}", status_code=204)
def delete_term(term_id: RecordId):
    require_found(service.delete_term(term_id), "Term")
