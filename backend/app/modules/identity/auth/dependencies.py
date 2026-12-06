from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.modules.identity.auth.service import authenticated_account
from app.modules.identity.exceptions import IdentityError

security_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_bearer),
) -> dict:
    return authenticated_account(credentials.credentials if credentials else None)


def require_roles(*allowed_roles: str):
    def role_checker(user: dict = Depends(get_current_user)) -> dict:
        user_role = user.get("role")
        if user_role.casefold() not in {role.casefold() for role in allowed_roles}:
            raise IdentityError("FORBIDDEN", "Manager permission required", 403)
        return user

    return role_checker
