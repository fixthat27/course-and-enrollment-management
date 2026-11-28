"""Parameterized T-SQL; profile keys use id in the approved DDL."""
from contextlib import closing
from app.database.connection import get_connection
from app.database.transaction import transaction

# Table/column identifiers below are application constants, never client input.
PROFILES = {
    "Student": ("Students", {"student_code", "department_id", "admission_year", "status"}),
    "Lecturer": ("Lecturers", {"lecturer_code", "department_id"}),
    "Manager": ("Managers", {"manager_code"}),
}
USER_COLUMNS = "u.id, u.email, u.full_name, u.dob, u.gender, u.role, u.status"


def _rows(cursor):
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _profile(cursor, user):
    if user is None:
        return None
    table, fields = PROFILES[user["role"].title()]
    columns = ", ".join("p." + f for f in sorted(fields))
    department = "department_id" in fields
    cursor.execute(
        f"SELECT p.id AS user_id, {columns}"
        + (", d.name AS department_name" if department else "")
        + f" FROM dbo.{table} p"
        + (" LEFT JOIN dbo.Departments d ON d.id = p.department_id" if department else "")
        + " WHERE p.id = ?", user["id"],
    )
    profiles = _rows(cursor)
    user["profile"] = profiles[0] if profiles else None
    return user


def _get(cursor, user_id):
    cursor.execute(f"SELECT {USER_COLUMNS} FROM dbo.Users u WHERE u.id = ?", user_id)
    rows = _rows(cursor)
    return _profile(cursor, rows[0] if rows else None)


def get_user_by_id(user_id):
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        return _get(cursor, user_id)


def get_user_by_email(email):
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute(f"SELECT {USER_COLUMNS}, u.password_hash FROM dbo.Users u WHERE u.email = ?", email)
        rows = _rows(cursor)
        return rows[0] if rows else None


def get_all_users(filters=None):
    """Filter in SQL, join department through the matching role, page by stable id."""
    from app.modules.identity.schemas import UserFilterQuery
    filters = filters or UserFilterQuery()
    where, params = [], []
    for field in ("role", "status"):
        value = getattr(filters, field)
        if value is not None:
            where.append(f"u.{field} = ?")
            params.append(value)
    if filters.q:
        # CHARINDEX treats %, _ and [ as literal search text.
        where.append("(CHARINDEX(?, u.full_name) > 0 OR CHARINDEX(?, u.email) > 0 "
                     "OR CHARINDEX(?, COALESCE(s.student_code, l.lecturer_code, m.manager_code)) > 0)")
        params.extend([filters.q] * 3)
    if filters.department_id is not None:
        where.append("COALESCE(s.department_id, l.department_id) = ?")
        params.append(filters.department_id)
    source = """ FROM dbo.Users u
        LEFT JOIN dbo.Students s ON s.id = u.id AND u.role = 'Student'
        LEFT JOIN dbo.Lecturers l ON l.id = u.id AND u.role = 'Lecturer'
        LEFT JOIN dbo.Managers m ON m.id = u.id AND u.role = 'Manager' """
    if where:
        source += " WHERE " + " AND ".join(where)
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute("SELECT COUNT(*)" + source, *params)
        total = cursor.fetchone()[0]
        cursor.execute(f"SELECT {USER_COLUMNS}, COALESCE(s.student_code, l.lecturer_code, m.manager_code) AS profile_code,"
                       " COALESCE(s.department_id, l.department_id) AS department_id" + source
                       + " ORDER BY u.id OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                       *params, filters.offset, filters.limit)
        items = _rows(cursor)
    return {"items": items, "total": total, "limit": filters.limit, "offset": filters.offset}


def create_user(data, password_hash):
    table, allowed = PROFILES[data["role"]]
    profile = {k: v for k, v in data["profile"].items() if k in allowed}
    with transaction() as connection, closing(connection.cursor()) as cursor:
        cursor.execute("""INSERT INTO dbo.Users
            (email, password_hash, full_name, dob, gender, role, status)
            OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?, ?)""",
            data["email"], password_hash, data["full_name"], data.get("dob"),
            data.get("gender"), data["role"], data["status"])
        user_id = cursor.fetchone()[0]
        columns = ", ".join(profile)
        placeholders = ", ".join("?" for _ in profile)
        cursor.execute(f"INSERT INTO dbo.{table} (id, {columns}) VALUES (?, {placeholders})",
                       user_id, *profile.values())
        return _get(cursor, user_id)


def update_user(user_id, changes):
    with transaction() as connection, closing(connection.cursor()) as cursor:
        # Serialize edits to the same account and read role inside this transaction.
        cursor.execute("SELECT role FROM dbo.Users WITH (UPDLOCK, HOLDLOCK) WHERE id = ?", user_id)
        row = cursor.fetchone()
        if row is None:
            return None
        table, allowed = PROFILES[row[0].title()]
        fields = {k: v for k, v in changes.items() if k in {"full_name", "dob", "gender", "status"}}
        if fields:
            assignments = ", ".join(f"{k} = ?" for k in fields)
            cursor.execute(f"UPDATE dbo.Users SET {assignments} WHERE id = ?", *fields.values(), user_id)
        profile = changes.get("profile", {})
        if profile:
            if set(profile) - allowed:
                raise ValueError("Profile fields do not match account role")
            assignments = ", ".join(f"{k} = ?" for k in profile)
            cursor.execute(f"UPDATE dbo.{table} SET {assignments} WHERE id = ?", *profile.values(), user_id)
            if cursor.rowcount != 1:
                raise ValueError("Account profile is missing")
        return _get(cursor, user_id)
