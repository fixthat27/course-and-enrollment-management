import pyodbc
from app.core.security import hash_password

from app.repositories import user_repository


def list_users():
    return user_repository.get_all_users()


def find_user(user_id: int):
    return user_repository.get_user_by_id(user_id)


def create_user(data):
    # Kiểm tra trùng trước khi INSERT.
    # UNIQUE trong SQL Server vẫn là lớp bảo vệ cuối cùng.
    existing_users = user_repository.get_all_users()

    for user in existing_users:
        if user["email"].casefold() == data.email.casefold():
            raise ValueError("Email already exists")

    user_data = data.model_dump(exclude={"password"})
    hashed_password = hash_password(data.password)

    try:
        user_id = user_repository.create_user(
            user_data,
            hashed_password,
        )
    except pyodbc.IntegrityError as exc:
        # Có thể xảy ra khi hai request đồng thời tạo cùng tài khoản.
        raise ValueError(
            "Email already exists"
        ) from exc

    return user_repository.get_user_by_id(user_id)


def update_user(user_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    return user_repository.update_user(user_id, changes)