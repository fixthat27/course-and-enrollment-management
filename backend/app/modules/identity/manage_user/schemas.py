from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.shared.types import ListSort
from app.modules.identity.schemas import InputModel
from app.modules.identity.validations import validate_patch, validate_profile


Role = Literal["Student", "Lecturer", "Manager"]


AccountStatus = Literal["Active", "Inactive", "Locked", "Suspended"]


class StudentProfileCreate(InputModel):
    """Optional enrollment details for server-issued student accounts."""

    department_id: int | None = Field(None, gt=0)
    admission_year: int | None = Field(None, ge=1956)
    status: Literal["Undergraduate", "Graduate", "Postgraduate"] | None = None


class Profile(StudentProfileCreate):
    """Role-specific fields submitted when creating or editing an account profile."""

    student_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")
    lecturer_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")
    manager_code: str | None = Field(None, min_length=1, max_length=20, pattern=r"\S")


class AccountCreate(InputModel):
    """Manager request to create an account and its matching role profile together."""

    full_name: str = Field(min_length=1, max_length=150, pattern=r"\S")
    dob: date | None = None
    gender: Literal["Male", "Female", "Other"] | None = None
    status: AccountStatus = "Active"
    profile: Profile = Field(default_factory=Profile)

    validate_profile = model_validator(mode="after")(validate_profile)


class StudentCreate(AccountCreate):
    """Student login credentials are issued by the server."""

    role: Literal["Student"] = "Student"
    personal_email: EmailStr = Field(max_length=254, description="Email to send issued credentials to for this creation only; not persisted")

    profile: StudentProfileCreate = Field(default_factory=StudentProfileCreate)


class LecturerProfileCreate(InputModel):
    """Department used to issue the lecturer login."""

    department_id: int = Field(gt=0)


class LecturerCreate(AccountCreate):
    """A lecturer receives credentials at their personal address."""

    role: Literal["Lecturer"]
    personal_email: EmailStr = Field(max_length=254, description="Email to send issued credentials to for this creation only; not persisted")
    profile: LecturerProfileCreate = Field(...)


class UserCreate(AccountCreate):
    """Manager supplies login credentials for staff accounts."""

    role: Literal["Manager"]
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(InputModel):
    """Manager PATCH request carrying only the account and profile fields to change."""

    full_name: str | None = Field(None, min_length=1, max_length=150, pattern=r"\S")
    dob: date | None = None
    gender: Literal["Male", "Female", "Other"] | None = None
    status: AccountStatus | None = None
    profile: Profile | None = None

    validate_patch = model_validator(mode="after")(validate_patch)


class UserResponse(BaseModel):
    """Public account projection for login, current-user, and Manager reads."""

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


class UserFilterQuery(InputModel):
    """Manager account search filters and pagination bounds."""

    sort: ListSort = "department"
    archive: bool | None = None
    role: Role | None = None
    status: AccountStatus | None = None
    q: str | None = Field(None, min_length=1, max_length=150, pattern=r"\S")
    department_id: int | None = Field(None, gt=0)
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class UserListResponse(BaseModel):
    """Page of matching accounts returned by Manager search."""

    items: list[UserResponse]
    total: int
    limit: int
    offset: int


UserRegister = StudentCreate | LecturerCreate | UserCreate


UserUpdateRequest = UserUpdate
