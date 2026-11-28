from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EnrollmentStatus = Literal["Verified", "Studying", "Completed", "Dropped"]


class StudentEnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_request_id: int
    class_request_id: int
    status: str
    # DECIMAL(5, 2) in SQL Server; pyodbc returns Decimal, exposed as a JSON number
    progress_score: float | None = None
    final_score: float | None = None
    letter_grade: str | None = None

    student_id: int
    student_code: str
    student_name: str

    class_id: int
    class_code: str
    lecturer_id: int

    course_id: int
    course_code: str
    course_title: str
    credits: int

    term_id: int
    academic_year: int
    semester: int


class _PaginationQuery(BaseModel):
    limit: int = Field(default=50, ge=1, le=200, description="Maximum number of records to return")
    offset: int = Field(default=0, ge=0, description="Number of records to skip")


# Filter for Manager and Lecturer
class StudentEnrollmentFilterQuery(_PaginationQuery): 
    student_id: int | None = Field(default=None, ge=1, description="Filter by student ID")
    class_id: int | None = Field(default=None, ge=1, description="Filter by course class ID")
    course_id: int | None = Field(default=None, ge=1, description="Filter by course ID")
    term_id: int | None = Field(default=None, ge=1, description="Filter by term ID")
    status: EnrollmentStatus | None = Field(
        default=None,
        description="Filter by status: Verified, Studying, Completed, or Dropped",
    )


# Filter for Student
class MyEnrollmentFilterQuery(_PaginationQuery):
    term_id: int | None = Field(default=None, ge=1, description="Filter by term ID")
    status: EnrollmentStatus | None = Field(
        default=None,
        description="Filter by status: Verified, Studying, Completed, or Dropped",
    )
