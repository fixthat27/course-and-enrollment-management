class AppError(Exception):
    """Base application error."""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UserNotFoundError(AppError):
    def __init__(self, message: str = "User not found"):
        super().__init__(message, status_code=404)


class AuthError(AppError):
    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(message, status_code=401)


class EmailAlreadyExistsError(AppError):
    def __init__(self, message: str = "Email already exists"):
        super().__init__(message, status_code=409)


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class ForbiddenError(AppError):
    def __init__(self, message: str = "You do not have permission to perform this action"):
        super().__init__(message, status_code=403)
