from pydantic import BaseModel, ConfigDict, Field

from app.shared.types import EnrollmentStatus


class StudentEnrollmentResponse(BaseModel):
    """Official enrollment joined to student, class, course, term and available grades."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_request_id: int
    class_request_id: int
    status: str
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
    """Pagination parameters for enrollment lists."""

    limit: int = Field(default=50, ge=1, le=200, description="Maximum number of records to return")
    offset: int = Field(default=0, ge=0, description="Number of records to skip")


class StudentEnrollmentFilterQuery(_PaginationQuery):
    """Manager and lecturer enrollment filters, applied within the caller’s access scope."""

    student_id: int | None = Field(default=None, ge=1, description="Filter by student ID")
    class_id: int | None = Field(default=None, ge=1, description="Filter by course class ID")
    course_id: int | None = Field(default=None, ge=1, description="Filter by course ID")
    term_id: int | None = Field(default=None, ge=1, description="Filter by term ID")
    status: EnrollmentStatus | None = Field(
        default=None,
        description="Filter by status: Verified, Studying, Completed, or Dropped",
    )


class MyEnrollmentFilterQuery(_PaginationQuery):
    """Filters for the authenticated student’s own enrollments."""

    term_id: int | None = Field(default=None, ge=1, description="Filter by term ID")
    status: EnrollmentStatus | None = Field(
        default=None,
        description="Filter by status: Verified, Studying, Completed, or Dropped",
    )
