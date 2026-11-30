from fastapi import APIRouter, HTTPException, status

from app.modules.courses import service
from app.modules.courses.schemas import (
    CourseCreate,
    CourseOfferingResponse,
    CourseResponse,
    CourseUpdate,
    TermUpdate,
    TermBase,
    CourseOfferingCreate,
    CourseOfferingUpdate,
    CourseOfferingBase,
    CourseClassResponse,
    CourseClassCreate,
    CourseClassUpdate,
    LecturerCourseParticipationResponse,
    LecturerCourseParticipationCreate,
)

router = APIRouter(prefix="/courses", tags=["Courses"])

# --- Course Endpoints ---
@router.get("", response_model=list[CourseResponse])
def get_courses():
    return service.list_courses()


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(course_id: int):
    course = service.get_course(course_id)
    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )
    return course


@router.post(
    "",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_course(payload: CourseCreate):
    try:
        return service.create_course(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.patch("/{course_id}", response_model=CourseResponse)
def update_course(course_id: int, payload: CourseUpdate):
    try:
        updated_course = service.update_course(
            course_id,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if updated_course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    return updated_course


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int):
    deleted = service.delete_course(course_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

# --- Course Offering Endpoints ---
@router.get("/offerings/{course_offering_id}", response_model=CourseOfferingResponse)
def get_course_offering(course_offering_id: int):
    course_offering = service.get_course_offering(course_offering_id)
    if course_offering is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course offering not found",
        )
    return course_offering

@router.post(
    "/offerings",
    response_model=CourseOfferingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_course_offering(payload: CourseOfferingCreate):
    try:
        return service.create_course_offering(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
        
@router.patch("/offerings/{course_offering_id}", response_model=CourseOfferingResponse)
def update_course_offering(course_offering_id: int, payload: CourseOfferingUpdate):
    try:
        updated_course_offering = service.update_course_offering(
            course_offering_id,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if updated_course_offering is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course offering not found",
        )

    return updated_course_offering

@router.delete("/offerings/{course_offering_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_offering(course_offering_id: int):
    deleted = service.delete_course_offering(course_offering_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course offering not found",
        )

# --- Course Class Endpoints ---
@router.get("/classes/{class_id}", response_model=CourseClassResponse)
def get_course_class(class_id: int):
    course_class = service.get_course_class(class_id)
    if course_class is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course class not found",
        )
    return course_class

@router.post(
    "/classes",
    response_model=CourseClassResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_course_class(payload: CourseClassCreate):
    try:
        return service.create_course_class(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
        
@router.patch("/classes/{class_id}", response_model=CourseClassResponse)
def update_course_class(class_id: int, payload: CourseClassUpdate):
    try:
        updated_course_class = service.update_course_class(
            class_id,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if updated_course_class is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course class not found",
        )

    return updated_course_class

@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_class(class_id: int):
    deleted = service.delete_course_class(class_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course class not found",
        )
        
# --- Lecturer Course Participation Endpoints ---
@router.get("/lecturer-participations/{participation_id}", response_model=LecturerCourseParticipationResponse)
def get_lecturer_course_participation(participation_id: int):
    participation = service.get_lecturer_course_participation(participation_id)
    if participation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lecturer-course participation not found",
        )
    return participation

@router.post(
    "/lecturer-participations",
    response_model=LecturerCourseParticipationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_lecturer_course_participation(payload: LecturerCourseParticipationCreate):
    try:
        return service.create_lecturer_course_participation(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
        
@router.patch("/lecturer-participations/{participation_id}", response_model=LecturerCourseParticipationResponse)
def update_lecturer_course_participation(participation_id: int, payload: LecturerCourseParticipationCreate):
    try:
        updated_participation = service.update_lecturer_course_participation(
            participation_id,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if updated_participation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lecturer-course participation not found",
        )

    return updated_participation

@router.delete("/lecturer-participations/{participation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecturer_course_participation(participation_id: int):
    deleted = service.delete_lecturer_course_participation(participation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lecturer-course participation not found",
        )
        
# ---Term Endpoints ---
@router.get("/terms/{term_id}", response_model=TermBase)
def get_term(term_id: int):
    term = service.get_term(term_id)
    if term is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Term not found",
        )
    return term
    
# --- Query Endpoints ---