from fastapi import APIRouter

from app.modules.courses.catalog.router import router as catalog_router
from app.modules.courses.classes.router import router as classes_router
from app.modules.courses.offerings.router import router as offerings_router
from app.modules.courses.participations.router import router as participations_router
from app.modules.courses.terms.router import router as terms_router

from app.modules.identity import router as identity_router
from app.modules.registration import router as registration_router
from app.modules.student_enrollments import router as student_enrollments_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(identity_router)

# Match the offerings collection before the dynamic /courses/{course_id} route.
api_router.include_router(offerings_router)
api_router.include_router(catalog_router)
api_router.include_router(classes_router)
api_router.include_router(participations_router)
api_router.include_router(terms_router)

api_router.include_router(student_enrollments_router)
api_router.include_router(registration_router)

