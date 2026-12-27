from datetime import date, datetime, timedelta, timezone

from app.modules.identity.exceptions import IdentityError


PROFILE_FIELDS = {
    "Student": {"student_code", "department_id", "admission_year", "status"},
    "Lecturer": {"lecturer_code", "department_id"},
    "Manager": {"manager_code"},
}


def validate_profile_fields(role, profile, create=False):
    fields = profile.model_fields_set
    code = role.lower() + "_code"
    if fields - PROFILE_FIELDS[role]:
        raise ValueError("Profile fields do not match account role")
    if create and role != "Student" and not getattr(profile, code):
        raise ValueError(f"{code} is required")
    for key in (code, "status"):
        if key in fields and getattr(profile, key) is None:
            raise ValueError(f"{key} cannot be null")


def admission_year_now():
    return datetime.now(timezone(timedelta(hours=7))).year


def validate_dates(data):
    today = date.today()
    dob = data.get("dob")
    if dob is not None and (dob < date(1930, 1, 1) or
            (today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))) < 16):
        raise IdentityError("INVALID_INPUT", "Date of birth must be from 1930 and age at least 16", 422)
    year = data.get("profile", {}).get("admission_year")
    if year is not None and year > admission_year_now():
        raise IdentityError("INVALID_INPUT", "Admission year cannot be in the future", 422)


def validate_profile(self):
    validate_profile_fields(self.role, self.profile, create=True)
    return self


def validate_patch(self):
    if not self.model_fields_set:
        raise ValueError("No fields provided for update")
    for key in ("full_name", "status", "profile"):
        if key in self.model_fields_set and getattr(self, key) is None:
            raise ValueError(f"{key} cannot be null")
    return self


def require_active_account(user):
    if user["status"].casefold() != "active":
        raise IdentityError("ACCOUNT_SUSPENDED", "Account is not active", 403)
