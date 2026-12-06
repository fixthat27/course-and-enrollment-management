from fastapi import APIRouter

from app.modules.courses import router as courses_router
from app.modules.identity import router as identity_router
from app.modules.registration import router as registration_router
from app.modules.student_enrollments import router as student_enrollments_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(identity_router)
api_router.include_router(courses_router)
api_router.include_router(student_enrollments_router)
api_router.include_router(registration_router)

