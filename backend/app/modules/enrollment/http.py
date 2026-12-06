from fastapi import HTTPException
from fastapi.routing import APIRoute

from app.shared.exceptions import AppError


class EnrollmentRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except AppError as exc:
                headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
                raise HTTPException(exc.status_code, detail=exc.message, headers=headers) from exc

        return handle
