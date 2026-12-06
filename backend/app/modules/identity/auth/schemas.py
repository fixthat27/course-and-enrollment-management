from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modules.identity.manage_user.schemas import UserResponse
from app.modules.identity.schemas import InputModel


class LoginRequest(InputModel):
    """Credentials submitted to the login endpoint."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    model_config = ConfigDict(extra="forbid")


class Token(BaseModel):
    """Successful login response containing the bearer token and public account."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


LoginResponse = Token
