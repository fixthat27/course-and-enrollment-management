import re
import secrets
import unicodedata

import pyodbc
from pydantic import validate_email

from .schemas import Profile
from app.modules.identity.mail import notify_account_created
from app.modules.identity.exceptions import IdentityError, UserNotFoundError, integrity_error
from app.modules.identity.manage_user import repository
from app.modules.identity.validations import PROFILE_FIELDS, admission_year_now, validate_dates, validate_profile_fields
from app.shared.database.transaction import transaction_cursor
from app.shared.utils import hash_password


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


def issued_login_email(full_name, suffix, fallback):
    normalized = unicodedata.normalize("NFKD", full_name.casefold().replace("đ", "d"))
    words = re.findall("[a-z0-9]+", "".join(c for c in normalized if not unicodedata.combining(c)))
    # Names outside the Latin alphabet still receive a unique code-based login.
    stem = words[-1] + "".join(word[0] for word in words[:-1]) if words else fallback
    if len(suffix) >= 64:
        raise IdentityError("INVALID_INPUT", "Department email prefix is too long for a login", 422)
    return f"{stem[:64 - len(suffix)]}{suffix}@example.com"


def lecturer_department_prefix(cursor, department_id):
    email = repository.department_email(cursor, department_id)
    try:
        _, normalized = validate_email(email or "")
    except ValueError:
        raise IdentityError("INVALID_INPUT", "Choose a department with a valid email", 422) from None
    return normalized.split("@")[0].lower()


def create_user(data):
    if data.role == "Manager" and repository.get_user_by_email(data.email):
        raise IdentityError("DUPLICATE_EMAIL", "Email already exists", 409)
    values = data.model_dump(exclude={"password", "personal_email"})
    values["profile"] = data.profile.model_dump(exclude_unset=True)
    profile = values["profile"]
    if data.role == "Student":
        profile["admission_year"] = profile.get("admission_year") or admission_year_now()
        profile.setdefault("status", "Undergraduate")
    validate_dates(values)
    try:
        password = data.password if data.role == "Manager" else secrets.token_urlsafe(16)
        password_hash = hash_password(password)
        with transaction_cursor() as cursor:
            if data.role == "Student":
                year = profile["admission_year"]
                number = repository.next_student_number(cursor, year)
                if number > 99999:
                    raise IdentityError("DUPLICATE_CODE", "No student codes left for this admission year", 409)
                profile["student_code"] = f"SV{year}{number:05d}"
                values["email"] = issued_login_email(data.full_name, f".student{year % 100:02d}{number:05d}", "student")
            elif data.role in ("Lecturer", "Manager"):
                key = data.role.lower() + "_code"
                if key not in profile:
                    profile[key] = repository.next_staff_code(cursor, data.role)
                    if profile[key] is None:
                        raise IdentityError("DUPLICATE_CODE", f"No {data.role} codes left", 409)
                if data.role == "Lecturer":
                    prefix = lecturer_department_prefix(cursor, profile["department_id"])
                    number = int(profile["lecturer_code"][2:])
                    values["email"] = issued_login_email(data.full_name, f".lecturer.{prefix}{number:05d}", "lecturer")
            if data.role != "Manager":
                profile["personal_email"] = data.personal_email
            user_id = repository.insert_account(cursor, values, password_hash)
            repository.insert_profile(cursor, user_id, values["role"], values["profile"])
            account = repository.read_account(cursor, user_id)
    except pyodbc.IntegrityError as exc:
        if data.role == "Manager" and repository.get_user_by_email(data.email):
            raise IdentityError("DUPLICATE_EMAIL", "Email already exists", 409) from exc
        raise integrity_error(exc) from exc

    if data.role != "Manager":
        notify_account_created(user_id, data.personal_email, values["email"], password)
    return account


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
    validate_dates(changes)
    try:
        with transaction_cursor() as cursor:
            role = repository.lock_role(cursor, user_id)
            if role is None:
                return None
            if profile and set(profile) - PROFILE_FIELDS[role]:
                raise IdentityError("INVALID_INPUT", "Profile fields do not match account role", 409)
            repository.patch_account(cursor, user_id, changes)
            if profile and not repository.patch_profile(cursor, user_id, role, profile):
                raise IdentityError("INVALID_INPUT", "Account profile is missing", 409)
            return repository.read_account(cursor, user_id)
    except pyodbc.IntegrityError as exc:
        raise integrity_error(exc) from exc
