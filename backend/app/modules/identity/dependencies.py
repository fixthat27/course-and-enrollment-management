from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.core.security import decode_access_token
from app.modules.identity import repository
from app.modules.identity.service import IdentityError

security_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_bearer),
) -> dict:
    if credentials is None:
        raise IdentityError("INVALID_CREDENTIALS", "Missing authentication token", 401)

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        user_id_raw = payload.get("sub")
        if user_id_raw is None:
            raise IdentityError("INVALID_CREDENTIALS", "Invalid token payload", 401)
        user_id = int(user_id_raw)
    except (JWTError, ValueError, TypeError) as exc:
        raise IdentityError("INVALID_CREDENTIALS", "Could not validate credentials", 401) from exc

    user = repository.get_user_by_id(user_id)
    if user is None:
        raise IdentityError("INVALID_CREDENTIALS", "User not found", 401)
    if user["status"].casefold() != "active":
        raise IdentityError("ACCOUNT_SUSPENDED", "Account is not active", 403)

    return user


def require_roles(*allowed_roles: str):
    def role_checker(user: dict = Depends(get_current_user)) -> dict:
        user_role = user.get("role")
        if user_role.casefold() not in {role.casefold() for role in allowed_roles}:
            raise IdentityError("FORBIDDEN", "Manager permission required", 403)
        return user

    return role_checker
