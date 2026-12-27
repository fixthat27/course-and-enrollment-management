from importlib import import_module

from fastapi import APIRouter

from app.modules.courses.catalog import router as catalog_router
from app.modules.courses.offerings import router as offerings_router
from app.modules.courses.participation import router as participation_router
from app.modules.enrollment.router import router as enrollment_router
from app.modules.facility.department import router as department_router
from app.modules.facility.term import router as term_router
from app.modules.identity.auth.router import auth_router
from app.modules.identity.directory import router as lecturer_directory_router
from app.modules.identity.manage_user.router import manager_router, users_router
from app.modules.registration.course.router import router as course_requests_router
from app.modules.registration.history.router import router as student_history_router
from app.modules.registration.schedule.router import router as student_schedule_router
from app.modules.reports.router import router as reports_router

# The requested package name "class" is a Python keyword.
classes_router = import_module("app.modules.courses.class.router")
class_requests = import_module("app.modules.registration.class.router")

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(lecturer_directory_router)
api_router.include_router(users_router)
api_router.include_router(manager_router)
api_router.include_router(reports_router)
api_router.include_router(offerings_router.router)  # Static /courses/offerings precedes /courses/{course_id}.
api_router.include_router(offerings_router.manager_router)
api_router.include_router(catalog_router.router)
api_router.include_router(catalog_router.manager_router)
api_router.include_router(classes_router.router)
api_router.include_router(classes_router.manager_router)
api_router.include_router(department_router.router)
api_router.include_router(department_router.manager_router)
api_router.include_router(participation_router.router)
api_router.include_router(participation_router.manager_router)
api_router.include_router(term_router.router)
api_router.include_router(term_router.manager_router)
api_router.include_router(enrollment_router)
api_router.include_router(course_requests_router)
api_router.include_router(student_schedule_router)
api_router.include_router(student_history_router)
api_router.include_router(class_requests.router)
api_router.include_router(class_requests.schedule_router)
