from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth Schemas ---

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


LoginResponse = Token  # Alias for backward compatibility


class TokenData(BaseModel):
    user_id: int | None = None
    email: str | None = None
    role: str | None = None


# --- User Schemas ---

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=150)
    dob: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    role: str = Field(default="Student")
    status: str = Field(default="Active", max_length=20)


UserRegister = UserCreate  # Alias for backward compatibility


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    dob: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    status: str | None = Field(default=None, max_length=20)


UserUpdateRequest = UserUpdate  # Alias for backward compatibility


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    dob: date | None = None
    gender: str | None = None
    role: str
    status: str
