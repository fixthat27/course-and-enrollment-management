import pyodbc

from app.modules.courses import repository


def list_courses():
    return repository.get_all_courses()


def get_course(course_id: int):
    return repository.get_course_by_id(course_id)


def create_course(course_data):
    data_dict = (
        course_data.model_dump(exclude_unset=True)
        if hasattr(course_data, "model_dump")
        else dict(course_data)
    )

    course_code = data_dict.get("course_code")
    if course_code:
        existing = repository.get_course_by_code(course_code)
        if existing:
            raise ValueError(f"Course code '{course_code}' already exists")

    try:
        course_id = repository.create_course(data_dict)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course code or title violates unique constraint") from exc

    return repository.get_course_by_id(course_id)


def update_course(course_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    existing_course = repository.get_course_by_id(course_id)
    if existing_course is None:
        return None

    new_code = changes.get("course_code")
    if new_code and new_code.upper() != existing_course["course_code"].upper():
        conflict = repository.get_course_by_code(new_code)
        if conflict and conflict["id"] != course_id:
            raise ValueError(f"Course code '{new_code}' already exists")

    try:
        return repository.update_course(course_id, changes)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course update violates unique constraint") from exc


def delete_course(course_id: int) -> bool:
    return repository.delete_course(course_id)
