from app.shared.http import Page, Paging, catalog_router
from app.shared.types import EnrollmentStatus, QueryId
from . import schemas, service


router = catalog_router("/manager/reports", "Reports", manager=True)


@router.get("/class-capacity", response_model=Page[schemas.Capacity])
def class_capacity(term_id: QueryId, page: Paging):
    return service.get_report("capacity", term_id, page)


@router.get("/course-demand", response_model=Page[schemas.Demand])
def course_demand(term_id: QueryId, page: Paging):
    return service.get_report("demand", term_id, page)


@router.get("/enrollments", response_model=Page[schemas.Enrollment])
def enrollments(term_id: QueryId, page: Paging, status: EnrollmentStatus | None = None):
    return service.get_report("enrollments", term_id, page, status)


@router.get("/lecturer-workload", response_model=Page[schemas.Workload])
def lecturer_workload(term_id: QueryId, page: Paging):
    return service.get_report("workload", term_id, page)


@router.get("/grade-statistics", response_model=Page[schemas.GradeStatistics])
def grade_statistics(term_id: QueryId, page: Paging):
    return service.get_report("statistics", term_id, page)


@router.get("/grade-rankings", response_model=Page[schemas.GradeRanking])
def grade_rankings(term_id: QueryId, page: Paging):
    return service.get_report("rankings", term_id, page)
