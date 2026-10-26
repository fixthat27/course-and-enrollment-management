from app.core.exceptions import AuthError, UserNotFoundError
from app.core.security import verify_password
from app.repositories import user_repository


def authenticate_user(email: str, password: str):
    user = user_repository.get_user_by_email(email)
    if user is None:
        raise AuthError("Invalid credentials")

    if not verify_password(password, user["password_hash"]):
        raise AuthError("Invalid credentials")

    return user


def get_current_user_by_email(email: str):
    user = user_repository.get_user_by_email(email)
    if user is None:
        raise UserNotFoundError()
    return user


def get_current_user(user_id: int):
    user = user_repository.get_user_by_id(user_id)
    if user is None:
        raise UserNotFoundError()
    return user
