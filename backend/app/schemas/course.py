from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

class CreateCourseRequest(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    start_date: datetime
    end_date: datetime
    status: Literal["Active", "Inactive"] = "Active"

class CourseResponse(BaseModel):
    id: int
    name: str
    description: str | None
    start_date: datetime
    end_date: datetime
    status: str
    
class UpdateCourseRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: Literal["Active", "Inactive"] | None = None
    