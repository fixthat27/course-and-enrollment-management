"""Identity business rules; no HTTP or SQL concerns."""
from datetime import date
import pyodbc
from pwdlib.exceptions import UnknownHashError
from app.core.exceptions import AppError, AuthError, UserNotFoundError
from app.core.security import hash_password, verify_password
from app.database.errors import is_unique_violation
from app.modules.identity import repository
from app.modules.identity.schemas import Profile, validate_profile_fields

class IdentityError(AppError):
    def __init__(self, code, message, status_code):
        super().__init__(message, status_code)
        self.code = code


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
    if user["status"].casefold() != "active":
        raise IdentityError("ACCOUNT_SUSPENDED", "Account is not active", 403)
    return user


def get_current_user_by_email(email):
    user = repository.get_user_by_email(email)
    if user is None:
        raise UserNotFoundError()
    return repository.get_user_by_id(user["id"])


def get_current_user(user_id):
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise UserNotFoundError()
    return user


def list_users(filters=None):
    return repository.get_all_users(filters)


def find_user(user_id):
    return repository.get_user_by_id(user_id)


def _validate_dates(data):
    today = date.today()
    dob = data.get("dob")
    if dob is not None and (dob < date(1930, 1, 1) or
            (today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))) < 16):
        raise IdentityError("INVALID_INPUT", "Date of birth must be from 1930 and age at least 16", 422)
    year = data.get("profile", {}).get("admission_year")
    if year is not None and year > today.year:
        raise IdentityError("INVALID_INPUT", "Admission year cannot be in the future", 422)


def _integrity_error(exc):
    # Classify known SQL Server error numbers without exposing SQL text to clients.
    if is_unique_violation(exc):
        if "email" in str(exc).lower():
            return IdentityError("DUPLICATE_EMAIL", "Email already exists", 409)
        return IdentityError("DUPLICATE_CODE", "Profile code already exists", 409)
    return IdentityError("INVALID_INPUT", "Data violates a database constraint", 409)


def create_user(data):
    if repository.get_user_by_email(data.email):
        raise IdentityError("DUPLICATE_EMAIL", "Email already exists", 409)
    values = data.model_dump(exclude={"password"})
    values["profile"] = data.profile.model_dump(exclude_unset=True)
    _validate_dates(values)
    try:
        return repository.create_user(values, hash_password(data.password))
    except pyodbc.IntegrityError as exc:
        if repository.get_user_by_email(data.email):
            raise IdentityError("DUPLICATE_EMAIL", "Email already exists", 409) from exc
        raise _integrity_error(exc) from exc


def update_user(user_id, changes):
    if not changes:
        raise IdentityError("INVALID_INPUT", "No fields provided for update", 422)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise UserNotFoundError()
    profile = changes.get("profile")
    if profile is not None:
        try:
            validate_profile_fields(user["role"].title(), Profile(**profile))
        except ValueError as exc:
            raise IdentityError("INVALID_INPUT", str(exc), 422) from exc
    _validate_dates(changes)
    try:
        return repository.update_user(user_id, changes)
    except pyodbc.IntegrityError as exc:
        raise _integrity_error(exc) from exc
    except ValueError as exc:
        raise IdentityError("INVALID_INPUT", str(exc), 409) from exc
