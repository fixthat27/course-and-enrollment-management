from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

class CreateCourseRequest(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    department: str = Field(min_length=1, max_length=100)
    credits: int = Field(ge=1, le=5)
    status: Literal["Active", "Inactive"] = "Active"

class CourseInformationResponse(BaseModel):
    id: int
    title: str
    description: str | None
    department: str
    credits: int
    status: str
    
class UpdateCourseRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    department: str | None = Field(default=None, min_length=1, max_length=100)
    credits: int | None = Field(default=None, ge=1, le=5)
    status: Literal["Active", "Inactive"] | None = None

