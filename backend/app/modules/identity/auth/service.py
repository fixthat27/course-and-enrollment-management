from jose import JWTError
from pwdlib.exceptions import UnknownHashError

from app.modules.identity.auth.tokens import create_access_token, decode_access_token
from app.modules.identity.exceptions import AuthError, IdentityError
from app.modules.identity.manage_user import repository
from app.modules.identity.validations import require_active_account
from app.shared.utils import verify_password


def authenticate_user(email, password):
    user = repository.get_user_by_email(email)
    if user is None:
        raise AuthError("Invalid credentials")
    try:
        valid = verify_password(password, user["password_hash"])
    except (ValueError, TypeError, UnknownHashError):
        valid = False
    if not valid:
        raise AuthError("Invalid credentials")
    require_active_account(user)
    return user


def login(email, password):
    user = authenticate_user(email, password)
    return {"access_token": create_access_token(user["id"]), "token_type": "bearer", "user": user}


def authenticated_account(token):
    if token is None:
        raise IdentityError("INVALID_CREDENTIALS", "Missing authentication token", 401)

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
    require_active_account(user)

    return user
