import pyodbc
from app.repositories import course_repository

def list_courses():
    return course_repository.get_all_courses()

def create_course(course_data):
    # Kiểm tra trùng trước khi INSERT.
    # UNIQUE trong SQL Server vẫn là lớp bảo vệ cuối cùng.
    existing_courses = course_repository.get_all_courses()

    for course in existing_courses:
        if course["name"].casefold() == course_data.name.casefold():
            raise ValueError("Course name already exists")

    course_dict = course_data.model_dump(exclude_unset=True)
    try:
        course_id = course_repository.create_course(course_dict)
    except pyodbc.IntegrityError as exc:
        # Có thể xảy ra khi hai request đồng thời tạo cùng khóa học.
        raise ValueError(
            "Course name already exists"
        ) from exc

    return course_repository.get_course_by_id(course_id)