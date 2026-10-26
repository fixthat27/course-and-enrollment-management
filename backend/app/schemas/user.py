from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=150)
    dob: date | None = None
    sex: str | None = Field(default=None, max_length=20)
    role: Literal["Student", "Lecturer", "Manager"]
    status: str = Field(default="Active", max_length=20)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    sex: str | None = Field(default=None, max_length=20)
    status: str | None = Field(default=None, max_length=20)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    dob: date | None
    sex: str | None
    role: str
    status: str