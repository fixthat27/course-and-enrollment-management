from app.shared.database.errors import is_unique_violation
from app.shared.exceptions import AppError


class AuthError(AppError):
    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(message, status_code=401)


class UserNotFoundError(AppError):
    def __init__(self, message: str = "User not found"):
        super().__init__(message, status_code=404)


class EmailAlreadyExistsError(AppError):
    def __init__(self, message: str = "Email already exists"):
        super().__init__(message, status_code=409)


class IdentityError(AppError):
    def __init__(self, code, message, status_code):
        super().__init__(message, status_code)
        self.code = code


def integrity_error(exc):
    # Classify known SQL Server error numbers without exposing SQL text to clients.
    if is_unique_violation(exc):
        if "email" in str(exc).lower():
            return IdentityError("DUPLICATE_EMAIL", "Email already exists", 409)
        return IdentityError("DUPLICATE_CODE", "Profile code already exists", 409)
    return IdentityError("INVALID_INPUT", "Data violates a database constraint", 409)
