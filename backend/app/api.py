from importlib import import_module

from fastapi import APIRouter

from app.modules.courses.catalog.router import router as catalog_router
from app.modules.courses.offerings.router import router as offerings_router
from app.modules.courses.participation.router import router as participation_router
from app.modules.enrollment.router import router as enrollment_router
from app.modules.facility.term.router import router as term_router
from app.modules.identity.auth.router import auth_router
from app.modules.identity.manage_user.router import manager_router, users_router
from app.modules.registration.confirmation.router import router as confirmation_router
from app.modules.registration.course.router import router as course_requests_router

# The requested package name "class" is a Python keyword.
classes_router = import_module("app.modules.courses.class.router").router
class_requests = import_module("app.modules.registration.class.router")

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(manager_router)
api_router.include_router(offerings_router)  # Static /courses/offerings precedes /courses/{course_id}.
api_router.include_router(catalog_router)
api_router.include_router(classes_router)
api_router.include_router(participation_router)
api_router.include_router(term_router)
api_router.include_router(enrollment_router)
api_router.include_router(course_requests_router)
api_router.include_router(confirmation_router)
api_router.include_router(class_requests.router)
api_router.include_router(class_requests.schedule_router)
