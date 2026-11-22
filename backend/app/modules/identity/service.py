import pyodbc

from app.core.exceptions import AuthError, UserNotFoundError
from app.core.security import hash_password, verify_password
from app.modules.identity import repository


def authenticate_user(email: str, password: str):
    user = repository.get_user_by_email(email)
    if user is None:
        raise AuthError("Invalid credentials")

    if not verify_password(password, user["password_hash"]):
        raise AuthError("Invalid credentials")

    return user


def get_current_user_by_email(email: str):
    user = repository.get_user_by_email(email)
    if user is None:
        raise UserNotFoundError()
    return user


def get_current_user(user_id: int):
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise UserNotFoundError()
    return user


def list_users():
    return repository.get_all_users()


def find_user(user_id: int):
    return repository.get_user_by_id(user_id)


def create_user(data):
    existing_users = repository.get_all_users()
    for user in existing_users:
        if user["email"].casefold() == data.email.casefold():
            raise ValueError("Email already exists")

    user_data = data.model_dump(exclude={"password"})
    hashed_password = hash_password(data.password)

    try:
        user_id = repository.create_user(user_data, hashed_password)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Email already exists") from exc

    return repository.get_user_by_id(user_id)


def update_user(user_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    return repository.update_user(user_id, changes)
