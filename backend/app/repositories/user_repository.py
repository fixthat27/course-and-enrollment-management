import pyodbc

from app.database.connection import get_connection


def get_all_users():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, email, full_name,
                   dob, sex, role, status
            FROM dbo.Users
            ORDER BY id
        """)

        columns = [column[0] for column in cursor.description]
        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
    finally:
        connection.close()


def get_user_by_email(email: str):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, email, password_hash, full_name,
                   dob, sex, role, status
            FROM dbo.Users
            WHERE email = ?
        """, email)

        row = cursor.fetchone()

        if row is None:
            return None

        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()


def get_user_by_id(user_id: int):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, email, full_name,
                   dob, sex, role, status
            FROM dbo.Users
            WHERE id = ?
        """, user_id)

        row = cursor.fetchone()

        if row is None:
            return None

        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))
    finally:
        connection.close()


def create_user(user_data: dict, password_hash: str):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Users (
                email, password_hash, full_name,
                dob, sex, role, status
            )
            OUTPUT INSERTED.id
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
            user_data["email"],
            password_hash,
            user_data["full_name"],
            user_data.get("dob"),
            user_data.get("sex"),
            user_data["role"],
            user_data["status"],
        )

        user_id = cursor.fetchone()[0]
        connection.commit()
        return user_id

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_user(user_id: int, changes: dict):
    allowed_fields = {"full_name", "sex", "status"}
    changes = {
        key: value
        for key, value in changes.items()
        if key in allowed_fields
    }

    if not changes:
        return get_user_by_id(user_id)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Tên cột lấy từ allowlist, giá trị vẫn dùng parameter.
        set_clause = ", ".join(
            f"{column} = ?" for column in changes
        )
        values = list(changes.values())

        cursor.execute(
            f"UPDATE dbo.Users SET {set_clause} WHERE id = ?",
            *values,
            user_id,
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return None

        connection.commit()

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return get_user_by_id(user_id)