import pyodbc

from app.database.connection import get_connection

def get_all_courses():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, description, credits, status
            FROM dbo.Courses
            ORDER BY id
        """)

        columns = [column[0] for column in cursor.description]
        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
    finally:
        connection.close()
        
def create_course(course_data):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Courses (name, description, credits, status)
            VALUES (?, ?, ?, ?);
        """, (
            course_data["name"],
            course_data.get("description"),
            course_data["credits"],
            course_data.get("status", "Active"),
        ))

        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()
        
def update_course(course_id: int, changes: dict):
    if not changes:
        raise ValueError("No fields provided for update")

    connection = get_connection()

    try:
        cursor = connection.cursor()
        set_clauses = []
        params = []

        for field, value in changes.items():
            set_clauses.append(f"{field} = ?")
            params.append(value)

        params.append(course_id)

        sql_query = f"""
            UPDATE dbo.Courses
            SET {', '.join(set_clauses)}
            WHERE id = ?;
        """

        cursor.execute(sql_query, params)
        connection.commit()

        if cursor.rowcount == 0:
            raise ValueError("Course not found")

    finally:
        connection.close()