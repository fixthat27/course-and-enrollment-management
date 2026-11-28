from fastapi import APIRouter

from app.modules.courses.router import router as courses_router
from app.modules.identity.router import auth_router, users_router
from app.modules.student_enrollments.router import router as student_enrollments_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(courses_router)
api_router.include_router(student_enrollments_router)
