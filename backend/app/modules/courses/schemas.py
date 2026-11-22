from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class CourseBase(BaseModel):
    course_code: str = Field(min_length=1, max_length=10)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=500)
    credits: int = Field(ge=0, le=5)
    department_id: int = Field(default=1)
    status: Literal["Active", "Inactive"] = "Active"


class CourseCreate(CourseBase):
    pass


# Backward compatibility alias
CreateCourseRequest = CourseCreate


class CourseUpdate(BaseModel):
    course_code: str | None = Field(default=None, min_length=1, max_length=10)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=500)
    credits: int | None = Field(default=None, ge=0, le=5)
    department_id: int | None = None
    status: Literal["Active", "Inactive"] | None = None


# Backward compatibility alias
UpdateCourseRequest = CourseUpdate


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    title: str
    description: str | None = None
    credits: int
    department_id: int
    status: str


# Backward compatibility alias
CourseInformationResponse = CourseResponse
