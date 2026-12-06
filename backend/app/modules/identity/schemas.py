"""Identity DTOs validated against the approved SQL Server DDL."""
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

Role = Literal["Student", "Lecturer", "Manager"]
AccountStatus = Literal["Active", "Inactive", "Locked", "Suspended"]

class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

class Profile(InputModel):
    student_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")
    lecturer_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")
    manager_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")
    department_id: int | None = Field(None, gt=0)
    admission_year: int | None = Field(None, ge=1956)
    status: Literal["Undergraduate", "Graduate", "Postgraduate"] | None = None

class LoginRequest(InputModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    model_config = ConfigDict(extra="forbid")

class UserCreate(InputModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=150, pattern=r"\S")
    dob: date | None = None
    gender: Literal["Male", "Female", "Other"] | None = None
    role: Role = "Student"
    status: AccountStatus = "Active"
    profile: Profile

    @model_validator(mode="after")
    def validate_profile(self):
        validate_profile_fields(self.role, self.profile, create=True)
        return self

class UserUpdate(InputModel):
    full_name: str | None = Field(None, min_length=1, max_length=150, pattern=r"\S")
    dob: date | None = None
    gender: Literal["Male", "Female", "Other"] | None = None
    status: AccountStatus | None = None
    profile: Profile | None = None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("No fields provided for update")
        for key in ("full_name", "status", "profile"):
            if key in self.model_fields_set and getattr(self, key) is None:
                raise ValueError(f"{key} cannot be null")
        return self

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
    if create and not getattr(profile, code):
        raise ValueError(f"{code} is required")
    for key in (code, "status"):
        if key in fields and getattr(profile, key) is None:
            raise ValueError(f"{key} cannot be null")

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    dob: date | None = None
    gender: str | None = None
    role: str
    status: str
    profile: dict | None = None
    profile_code: str | None = None
    department_id: int | None = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class UserFilterQuery(InputModel):
    role: Role | None = None
    status: AccountStatus | None = None
    q: str | None = Field(None, min_length=1, max_length=150, pattern=r"\S")
    department_id: int | None = Field(None, gt=0)
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)

class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    limit: int
    offset: int

LoginResponse = Token
UserRegister = UserCreate
UserUpdateRequest = UserUpdate
