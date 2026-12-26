"""HTTP adapters for the course and facility routers."""

import logging
from typing import Annotated, Generic, TypeVar

from fastapi import APIRouter, Depends, Path, Query
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel
import pyodbc

from app.modules.identity.auth.dependencies import get_current_user, require_roles
from app.shared.exceptions import AppError, CommandError
from app.shared.http_errors import error_response
from app.shared.types import MAX_SQL_INT


logger = logging.getLogger(__name__)
Item = TypeVar("Item")
RecordId = Annotated[int, Path(gt=0, le=MAX_SQL_INT)]
Account = Annotated[dict, Depends(get_current_user)]
MANAGER = Depends(require_roles("Manager"))


class Page(BaseModel, Generic[Item]):
    """Stable page including the total before pagination."""

    items: list[Item]
    total: int
    limit: int
    offset: int


def pagination(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=MAX_SQL_INT)):
    return limit, offset


Paging = Annotated[tuple[int, int], Depends(pagination)]


class ErrorDetail(BaseModel):
    """Public error details without SQL diagnostics."""

    code: str
    message: str
    details: dict


class ErrorResponse(BaseModel):
    """Course and facility error envelope."""

    error: ErrorDetail


class CatalogRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                fields = [{"location": e["loc"], "type": e["type"]} for e in exc.errors()]
                return error_response(422, "VALIDATION_ERROR", "Invalid request fields", {"fields": fields})
            except AppError as exc:
                if exc.status_code == 401:
                    return error_response(401, "UNAUTHENTICATED", "Authentication is required")
                return error_response(exc.status_code, getattr(exc, "code", "INTERNAL_ERROR"), exc.message)
            except CommandError as exc:
                return error_response(exc.status_code, exc.code, str(exc))
            except (pyodbc.Error, ResponseValidationError) as exc:
                logger.error("Catalog operation %s failed (%s)", self.name, type(exc).__name__)
                return error_response(500, "INTERNAL_ERROR", "Unable to process catalog operation")

        return handle


def catalog_router(prefix, tag, *, manager=False):
    """Authenticate reads too. Mixed routers add MANAGER to each write."""
    return APIRouter(
        prefix=prefix, tags=[tag], route_class=CatalogRoute,
        dependencies=[MANAGER if manager else Depends(get_current_user)],
        responses={s: {"model": ErrorResponse} for s in (401, 403, 404, 409, 422, 500)},
    )


def require_found(record, resource: str):
    if record is None or record is False:
        raise CommandError(f"{resource} not found", "RESOURCE_NOT_FOUND", 404)
    return record
