from app.database.connection import get_connection

# --- Course Query Functions ---

def get_all_courses():
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_code, title, description, credits, department_id, status
            FROM dbo.Courses
            ORDER BY id
        """)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()


def get_course_by_id(course_id: int):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_code, title, description, credits, department_id, status
            FROM dbo.Courses
            WHERE id = ?
        """, course_id)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()


def get_course_by_code(course_code: str):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_code, title, description, credits, department_id, status
            FROM dbo.Courses
            WHERE UPPER(course_code) = UPPER(?)
        """, course_code)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()

def get_courses_by_department(department_name: str):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT c.id, c.course_code, c.title, c.description, c.credits, d.name AS department_name, c.status
            FROM dbo.Courses AS c
                JOIN dbo.Departments AS d ON c.department_id = d.id
            WHERE UPPER(d.name) = UPPER(?)
            ORDER BY c.id
        """, department_name)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()

def get_courses_by_status(status: str):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_code, title, description, credits, department_id, status
            FROM dbo.Courses
            WHERE UPPER(status) = UPPER(?)
            ORDER BY id
        """, status)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()

# --- Course Management Functions ---

def create_course(course_data: dict) -> int:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Courses (
                course_code, title, description, credits, department_id, status
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?);
        """, (
            course_data["course_code"],
            course_data["title"],
            course_data.get("description"),
            course_data["credits"],
            course_data.get("department_id", 1),
            course_data.get("status", "Active"),
        ))
        course_id = cursor.fetchone()[0]
        connection.commit()
        return course_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_course(course_id: int, changes: dict):
    allowed_fields = {"course_code", "title", "description", "credits", "department_id", "status"}
    filtered_changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not filtered_changes:
        return get_course_by_id(course_id)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        set_clauses = [f"{field} = ?" for field in filtered_changes]
        params = list(filtered_changes.values())
        params.append(course_id)

        sql_query = f"""
            UPDATE dbo.Courses
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """
        cursor.execute(sql_query, params)

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_course_by_id(course_id)


def delete_course(course_id: int) -> bool:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM dbo.Courses WHERE id = ?", course_id)
        if cursor.rowcount == 0:
            connection.rollback()
            return False
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
# --- Term Management Functions ---
def get_all_terms():
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, academic_year, semester
            FROM dbo.Terms
            ORDER BY id
        """)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()

def get_term_by_id(term_id: int):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, academic_year, semester
            FROM dbo.Terms
            WHERE id = ?
        """, term_id)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()

def create_term(term_data: dict) -> int:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Terms (
                academic_year, semester
            )
            OUTPUT INSERTED.id
            VALUES (?, ?);
        """, (
            term_data["academic_year"],
            term_data["semester"],
        ))
        term_id = cursor.fetchone()[0]
        connection.commit()
        return term_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
def update_term(term_id: int, changes: dict):
    allowed_fields = {"academic_year", "semester"}
    filtered_changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not filtered_changes:
        return get_term_by_id(term_id)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        set_clauses = [f"{field} = ?" for field in filtered_changes]
        params = list(filtered_changes.values())
        params.append(term_id)

        sql_query = f"""
            UPDATE dbo.Terms
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """
        cursor.execute(sql_query, params)

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_term_by_id(term_id)

def delete_term(term_id: int) -> bool:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM dbo.Terms WHERE id = ?", term_id)
        if cursor.rowcount == 0:
            connection.rollback()
            return False
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

# --- Course Offering Management Functions ---
def get_all_course_offerings():
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_id, term_id, status
            FROM dbo.CourseOfferings
            ORDER BY id
        """)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()

def get_course_offering_by_id(offering_id: int):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_id, term_id, status
            FROM dbo.CourseOfferings
            WHERE id = ?
        """, offering_id)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()
        
def create_course_offering(offering_data: dict) -> int:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.CourseOfferings (
                course_id, term_id, status
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?);
        """, (
            offering_data["course_id"],
            offering_data["term_id"],
            offering_data.get("status", "Open"),
        ))
        offering_id = cursor.fetchone()[0]
        connection.commit()
        return offering_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
def update_course_offering(offering_id: int, changes: dict):
    allowed_fields = {"course_id", "term_id", "status"}
    filtered_changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not filtered_changes:
        return get_course_offering_by_id(offering_id)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        set_clauses = [f"{field} = ?" for field in filtered_changes]
        params = list(filtered_changes.values())
        params.append(offering_id)

        sql_query = f"""
            UPDATE dbo.CourseOfferings
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """
        cursor.execute(sql_query, params)

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_course_offering_by_id(offering_id)

def delete_course_offering(offering_id: int) -> bool:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM dbo.CourseOfferings WHERE id = ?", offering_id)
        if cursor.rowcount == 0:
            connection.rollback()
            return False
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
# --- Course Class Management Functions ---
def get_course_class_by_id(class_id: int):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, course_offering_id, class_code, lecturer, room, day_of_week, start_time, end_time, capacity, status
            FROM dbo.CourseClasses
            WHERE id = ?
        """, class_id)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()
        
def create_course_class(class_data: dict) -> int:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.CourseClasses (
                course_offering_id, class_code, lecturer, room, day_of_week, start_time, end_time, capacity, status
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            class_data["course_offering_id"],
            class_data["class_code"],
            class_data["lecturer"],
            class_data["room"],
            class_data["day_of_week"],
            class_data["start_time"],
            class_data["end_time"],
            class_data["capacity"],
            class_data.get("status", "Active"),
        ))
        class_id = cursor.fetchone()[0]
        connection.commit()
        return class_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
def update_course_class(class_id: int, changes: dict):
    allowed_fields = {"course_offering_id", "class_code", "lecturer", "room", "day_of_week", "start_time", "end_time", "capacity", "status"}
    filtered_changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not filtered_changes:
        return get_course_class_by_id(class_id)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        set_clauses = [f"{field} = ?" for field in filtered_changes]
        params = list(filtered_changes.values())
        params.append(class_id)

        sql_query = f"""
            UPDATE dbo.CourseClasses
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """
        cursor.execute(sql_query, params)

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_course_class_by_id(class_id)

def delete_course_class(class_id: int) -> bool:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM dbo.CourseClasses WHERE id = ?", class_id)
        if cursor.rowcount == 0:
            connection.rollback()
            return False
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
# --- Lecturer-Course Participation Management Functions ---
def get_lecturer_course_participation_by_id(participation_id: int):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, lecturer, course_id, course_name
            FROM dbo.LecturerCourseParticipations
            WHERE id = ?
        """, participation_id)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()

def create_lecturer_course_participation(participation_data: dict) -> int:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.LecturerCourseParticipations (
                lecturer, course_id, course_name
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?);
        """, (
            participation_data["lecturer"],
            participation_data["course_id"],
            participation_data["course_name"],
        ))
        participation_id = cursor.fetchone()[0]
        connection.commit()
        return participation_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
def update_lecturer_course_participation(participation_id: int, changes: dict):
    allowed_fields = {"lecturer", "course_id", "course_name"}
    filtered_changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not filtered_changes:
        return get_lecturer_course_participation_by_id(participation_id)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        set_clauses = [f"{field} = ?" for field in filtered_changes]
        params = list(filtered_changes.values())
        params.append(participation_id)

        sql_query = f"""
            UPDATE dbo.LecturerCourseParticipations
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """
        cursor.execute(sql_query, params)

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_lecturer_course_participation_by_id(participation_id)

def delete_lecturer_course_participation(participation_id: int) -> bool:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM dbo.LecturerCourseParticipations WHERE id = ?", participation_id)
        if cursor.rowcount == 0:
            connection.rollback()
            return False
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
        
def get_course_by_lecturer(lecturer_name: str):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT DISTINCT c.id, c.course_code, c.title, c.credits, d.name AS department_name, c.status
            FROM dbo.Courses AS c
                JOIN dbo.Departments AS d ON c.department_id = d.id
                JOIN dbo.LecturerCourseParticipations AS lcp ON c.id = lcp.course_id
                JOIN dbo.Lecturer AS l ON lcp.lecturer = l.name
            WHERE UPPER(lcp.lecturer) = UPPER(?)
            ORDER BY c.id
        """, lecturer_name)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        connection.close()
        
