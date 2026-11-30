from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

# --- Course Schemas ---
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

# --- Term Schemas ---
class TermBase(BaseModel):
    academic_year: int = Field(ge=1930, le=2100)
    semester: int = Field(ge=1, le=3)
    
class TermUpdate(TermBase):
    academic_year: int | None = Field(default=None, ge=1930, le=2100)
    semester: int | None = Field(default=None, ge=1, le=3)
    
# --- Course Offering Schemas ---
class CourseOfferingBase(BaseModel):
    course_id: int
    term_id: int
    status: Literal["Open", "Closed"] = "Open"
    
class CourseOfferingCreate(CourseOfferingBase):
    pass

class CourseOfferingUpdate(BaseModel):
    course_id: int | None = None
    term_id: int | None = None
    status: Literal["Open", "Closed"] | None = None

class CourseOfferingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    term_id: int
    status: str
    
# --- Course Class Schemas ---
class CourseClassBase(BaseModel):
    course_offering_id: int
    class_code: str = Field(min_length=1, max_length=10)
    lecturer: str = Field(min_length=1, max_length=255)
    room: str = Field(min_length=1, max_length=50)
    day_of_week: Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    start_time: str = Field(regex=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(regex=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    capacity: int = Field(ge=0)
    status: Literal["Active", "Inactive"] = "Active"
    
class CourseClassCreate(CourseClassBase):
    pass

class CourseClassUpdate(BaseModel):
    course_offering_id: int | None = None
    class_code: str | None = Field(default=None, min_length=1, max_length=10)
    lecturer: str | None = Field(default=None, min_length=1, max_length=255)
    room: str | None = Field(default=None, min_length=1, max_length=50)
    day_of_week: Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"] | None = None
    start_time: str | None = Field(default=None, regex=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, regex=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    capacity: int | None = Field(default=None, ge=0)
    status: Literal["Active", "Inactive"] | None = None
    
class CourseClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_offering_id: int
    class_code: str
    lecturer: str
    room: str
    day_of_week: str
    start_time: str
    end_time: str
    capacity: int
    status: str
    
# --- Lecturer-Course Participation Schemas ---
class LecturerCourseParticipationsBase(BaseModel):
    lecturer: str = Field(min_length=1, max_length=255)
    course_id: list[str] = Field(min_length=1)
    course_name: list[str] = Field(min_length=1)
    
class LecturerCourseParticipationCreate(LecturerCourseParticipationsBase):
    pass

class LecturerCourseParticipationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lecturer: str
    course_id: list[str]
    course_name: list[str]