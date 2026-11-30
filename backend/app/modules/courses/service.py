import pyodbc

from app.modules.courses import repository

# --- Course Service Functions ---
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

# --- Term Service Functions ---
def list_terms():
    return repository.get_all_terms()

def get_term(term_id: int):
    return repository.get_term_by_id(term_id)

def create_term(term_data):
    data_dict = (
        term_data.model_dump(exclude_unset=True)
        if hasattr(term_data, "model_dump")
        else dict(term_data)
    )

    try:
        term_id = repository.create_term(data_dict)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Term violates unique constraint") from exc

    return repository.get_term_by_id(term_id)

def update_term(term_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    existing_term = repository.get_term_by_id(term_id)
    if existing_term is None:
        return None

    try:
        return repository.update_term(term_id, changes)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Term update violates unique constraint") from exc
    
def delete_term(term_id: int) -> bool:
    return repository.delete_term(term_id)

# --- Course Offering Service Functions ---
def list_course_offerings():
    return repository.get_all_course_offerings()

def get_course_offering(course_offering_id: int):
    return repository.get_course_offering_by_id(course_offering_id)

def create_course_offering(course_offering_data):
    data_dict = (
        course_offering_data.model_dump(exclude_unset=True)
        if hasattr(course_offering_data, "model_dump")
        else dict(course_offering_data)
    )

    try:
        course_offering_id = repository.create_course_offering(data_dict)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course offering violates unique constraint") from exc

    return repository.get_course_offering_by_id(course_offering_id)

def update_course_offering(course_offering_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    existing_course_offering = repository.get_course_offering_by_id(course_offering_id)
    if existing_course_offering is None:
        return None

    try:
        return repository.update_course_offering(course_offering_id, changes)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course offering update violates unique constraint") from exc
    
def delete_course_offering(course_offering_id: int) -> bool:
    return repository.delete_course_offering(course_offering_id)

# --- Course Class Service Functions ---
def get_course_class(class_id: int):
    return repository.get_course_class_by_id(class_id)

def create_course_class(class_data):
    data_dict = (
        class_data.model_dump(exclude_unset=True)
        if hasattr(class_data, "model_dump")
        else dict(class_data)
    )

    try:
        class_id = repository.create_course_class(data_dict)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course class violates unique constraint") from exc

    return repository.get_course_class_by_id(class_id)

def update_course_class(class_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    existing_class = repository.get_course_class_by_id(class_id)
    if existing_class is None:
        return None

    try:
        return repository.update_course_class(class_id, changes)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Course class update violates unique constraint") from exc
    
def delete_course_class(class_id: int) -> bool:
    return repository.delete_course_class(class_id)


# --- Lecturer-Course Participation Service Functions ---
def get_lecturer_course_participation(participation_id: int):
    return repository.get_lecturer_course_participation_by_id(participation_id)

def create_lecturer_course_participation(participation_data):
    data_dict = (
        participation_data.model_dump(exclude_unset=True)
        if hasattr(participation_data, "model_dump")
        else dict(participation_data)
    )

    try:
        participation_id = repository.create_lecturer_course_participation(data_dict)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Lecturer-course participation violates unique constraint") from exc

    return repository.get_lecturer_course_participation_by_id(participation_id)

def update_lecturer_course_participation(participation_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    existing_participation = repository.get_lecturer_course_participation_by_id(participation_id)
    if existing_participation is None:
        return None

    try:
        return repository.update_lecturer_course_participation(participation_id, changes)
    except pyodbc.IntegrityError as exc:
        raise ValueError("Lecturer-course participation update violates unique constraint") from exc
    
def delete_lecturer_course_participation(participation_id: int) -> bool:
    return repository.delete_lecturer_course_participation(participation_id)

# --- Additional Service Functions ---
def get_courses_by_department(department_name: str):
    return repository.get_courses_by_department(department_name)

def get_course_by_lecturer(lecturer_name: str):
    return repository.get_course_by_lecturer(lecturer_name)
