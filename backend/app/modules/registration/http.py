import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.routing import APIRoute
import pyodbc

from .schemas import ErrorResponse, RegistrationFilterQuery
from app.modules.identity.auth.dependencies import get_current_user
from app.modules.identity.exceptions import IdentityError
from app.modules.registration.validations import require_active_student
from app.shared.exceptions import AppError
from app.shared.http_errors import error_response
from app.shared.types import MAX_SQL_INT


logger = logging.getLogger(__name__)


class RegistrationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                fields = [
                    {"location": error["loc"], "type": error["type"]}
                    for error in exc.errors()
                ]
                return error_response(422, "VALIDATION_ERROR", "Invalid request fields.", {"fields": fields})
            except HTTPException as exc:
                if exc.status_code == 401:
                    return error_response(
                        401, "UNAUTHENTICATED", "Authentication is required.", headers=exc.headers,
                    )
                raise
            except AppError as exc:
                if isinstance(exc, IdentityError) and exc.status_code == 401:
                    return error_response(401, "UNAUTHENTICATED", "Authentication is required.")
                return error_response(
                    exc.status_code, getattr(exc, "code", "INTERNAL_ERROR"),
                    exc.message, getattr(exc, "details", None),
                )
            except (pyodbc.Error, ResponseValidationError) as exc:
                logger.error("Registration route %s failed (%s)", self.name, type(exc).__name__)
                return error_response(500, "INTERNAL_ERROR", "Registration could not be processed.")

        return handle


def _student_id(user: Annotated[dict, Depends(get_current_user)]) -> int:
    require_active_student(user)
    return user["id"]


StudentId = Annotated[int, Depends(_student_id)]


RequestId = Annotated[int, Path(gt=0, le=MAX_SQL_INT)]


Filters = Annotated[RegistrationFilterQuery, Query()]


def registration_router():
    """Create a feature router with the registration error contract."""
    return APIRouter(
        prefix="/student",
        tags=["Registration"],
        route_class=RegistrationRoute,
        responses={
            401: {"model": ErrorResponse, "description": "Authentication required"},
            403: {"model": ErrorResponse, "description": "Student account or profile is invalid"},
            404: {"model": ErrorResponse, "description": "Resource unavailable"},
            409: {"model": ErrorResponse, "description": "Registration conflict"},
            422: {"model": ErrorResponse, "description": "Invalid request"},
            500: {"model": ErrorResponse, "description": "Registration could not be processed"},
        },
    )
