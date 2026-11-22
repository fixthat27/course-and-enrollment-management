from app.database.connection import get_connection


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
