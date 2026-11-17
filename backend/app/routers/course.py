from fastapi import APIRouter, Depends, HTTPException
from app.schemas.course import (
    CreateCourseRequest,
    CourseInformationResponse,
    UpdateCourseRequest,
)
from app.services import course_service

router = APIRouter(prefix="/courses", tags=["Courses"])

@router.get("", response_model=list[CourseInformationResponse])
def get_courses():
    return course_service.list_courses()

@router.post("", response_model=CourseInformationResponse)
def create_course(course_data: CreateCourseRequest):
    return course_service.create_course(course_data)

@router.patch("/{course_id}", response_model=CourseInformationResponse)
def update_course(course_id: int, changes: UpdateCourseRequest):
    try:
        updated_course = course_service.update_course(
            course_id,
            changes.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if updated_course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found",
        )

    return updated_course