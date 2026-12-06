from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.modules.identity.exceptions import AuthError, UserNotFoundError
from app.shared.exceptions import AppError
from app.shared.http_errors import error_response


class IdentityRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError:
                return error_response(422, "INVALID_INPUT", "Invalid request fields")
            except AppError as exc:
                code = getattr(exc, "code", "INVALID_INPUT")
                if isinstance(exc, AuthError):
                    code = "INVALID_CREDENTIALS"
                elif isinstance(exc, UserNotFoundError):
                    code = "USER_NOT_FOUND"
                return error_response(exc.status_code, code, exc.message)
        return handle
