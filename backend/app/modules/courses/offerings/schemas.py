from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..shared.schemas import PatchModel

""" 
    Terms need to be represented with Course Code, Name, Term and Status
    e.g: 
    {
        "id": 1,
        "course_code": "CS101",
        "course_name": "Introduction to Computer Science",
        "term": 20261,
        "status": "Open"
    }
"""


OfferingStatus = Literal["Open", "Closed"]

class CourseOfferingBase(BaseModel):
    course_code: str
    course_name: str
    term: int
    status: OfferingStatus = "Open"


class CourseOfferingCreate(CourseOfferingBase):
    """Course and term pair to open for registration."""


class CourseOfferingUpdate(PatchModel):
    course_code: str | None = None
    course_name: str | None = None
    term: int | None = None
    status: OfferingStatus | None = None


class CourseOfferingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_code: str
    course_name: str
    term: int
    status: str
