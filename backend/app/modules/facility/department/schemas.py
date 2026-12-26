from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.shared.schemas import PatchModel


Name = Annotated[str, Field(min_length=1, max_length=150)]
Email = Annotated[EmailStr, Field(max_length=255)]


class DepartmentCreate(BaseModel):
    """A department with an optional contact address."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Name
    email: Email | None = None


class DepartmentUpdate(PatchModel):
    """Edit a department or clear its email explicitly."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nullable_fields = frozenset({"email"})

    name: Name | None = None
    email: Email | None = None


class DepartmentResponse(BaseModel):
    """Department returned by the directory and Manager endpoints."""

    id: int
    name: str
    email: str | None
