from pydantic import BaseModel
from app.shared.types import EnrollmentStatus


class Capacity(BaseModel):
    """All occupied seats, including completed and dropped enrollments."""

    class_id: int
    class_code: str
    course_code: str
    capacity: int
    enrolled_count: int
    remaining_seats: int


class Demand(BaseModel):
    """One offering and its conversion from locked requests."""

    offering_id: int
    course_code: str
    title: str
    total_course_requests: int
    locked_requests: int
    enrolled_count: int
    conversion_percent: float | None
    demand_rank: int
    previous_enrolled: int | None


class Enrollment(BaseModel):
    """Official term enrollment for the Manager."""

    enrollment_id: int
    student_code: str
    full_name: str
    course_code: str
    class_code: str
    term_id: int
    status: EnrollmentStatus
    progress_score: float | None
    final_score: float | None
    letter_grade: str | None


class Workload(BaseModel):
    """Number of classes per lecturer in a term."""

    lecturer_id: int
    lecturer_code: str
    full_name: str
    class_count: int


class GradeStatistics(BaseModel):
    """Class final-score distribution, preserving tied modes."""

    class_id: int
    class_code: str
    course_code: str
    graded: int
    ungraded: int
    average: float | None
    median: float | None
    modes: list[float]
    variance: float | None
    stddev: float | None


class GradeRanking(BaseModel):
    """Student ranking on credit-weighted final exam scores."""

    student_code: str
    full_name: str
    weighted_score: float
    row_number: int
    score_rank: int
    dense_rank: int
