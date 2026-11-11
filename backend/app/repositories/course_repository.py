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