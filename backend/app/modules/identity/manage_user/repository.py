"""Parameterized T-SQL; profile keys use id in the approved DDL."""
from contextlib import closing

from app.modules.identity.validations import PROFILE_FIELDS
from app.shared.database.connection import get_connection
from app.shared.database.rows import fetch_all_dicts

# Table/column identifiers below are application constants, never client input.
PROFILE_TABLES = {"Student": "Students", "Lecturer": "Lecturers", "Manager": "Managers"}
USER_COLUMNS = "u.id, u.email, u.full_name, u.dob, u.gender, u.role, u.status"


def _profile(cursor, user):
    """Join the role-specific profile to its department when applicable.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user: Account dictionary to enrich, or None.

    Returns:
        The account with its profile, or None if the account is missing.
    """
    if user is None:
        return None
    role = user["role"].title()
    table, fields = PROFILE_TABLES[role], PROFILE_FIELDS[role]
    columns = ", ".join("p." + f for f in sorted(fields))
    department = "department_id" in fields
    cursor.execute(
        f"SELECT p.id AS user_id, {columns}"
        + (", d.name AS department_name" if department else "")
        + f" FROM dbo.{table} p"
        + (" LEFT JOIN dbo.Departments d ON d.id = p.department_id" if department else "")
        + " WHERE p.id = ?", user["id"],
    )
    profiles = fetch_all_dicts(cursor)
    user["profile"] = profiles[0] if profiles else None
    return user


def read_account(cursor, user_id):
    """Read an account and its role profile by primary key on the caller's connection.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user_id: User primary key.

    Returns:
        The account with a nullable profile, or None.
    """
    cursor.execute(f"SELECT {USER_COLUMNS} FROM dbo.Users u WHERE u.id = ?", user_id)
    rows = fetch_all_dicts(cursor)
    return _profile(cursor, rows[0] if rows else None)


def get_user_by_id(user_id):
    """Read an account and profile by primary key on a short-lived connection.

    Args:
        user_id: User primary key.

    Returns:
        Public account columns and profile, or None.
    """
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        return read_account(cursor, user_id)


def get_user_by_email(email):
    """Look up login credentials for an exact account email.

    Args:
        email: Account email address.

    Returns:
        Account columns including the password hash, or None.
    """
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute(f"SELECT {USER_COLUMNS}, u.password_hash FROM dbo.Users u WHERE u.email = ?", email)
        rows = fetch_all_dicts(cursor)
        return rows[0] if rows else None


def get_all_users(filters=None):
    """Filter by role, status, department and literal substring of name, email or profile code.

    Args:
        filters: Optional role, status, department, text and page bounds.

    Returns:
        Items in the requested order, total matching count, limit and offset.
    """
    from app.modules.identity.manage_user.schemas import UserFilterQuery
    filters = filters or UserFilterQuery()
    where, params = [], []
    for field in ("role", "status"):
        value = getattr(filters, field)
        if value is not None:
            where.append(f"u.{field} = ?")
            params.append(value)
    if filters.archive is not None:
        where.append("UPPER(u.status) <> 'ACTIVE'" if filters.archive else "UPPER(u.status) = 'ACTIVE'")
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
        LEFT JOIN dbo.Managers m ON m.id = u.id AND u.role = 'Manager'
        LEFT JOIN dbo.Departments d ON d.id = COALESCE(s.department_id, l.department_id) """
    order = {
        "department": "CASE WHEN d.name IS NULL THEN 1 ELSE 0 END, d.name, u.full_name, u.id",
        "name": "u.full_name, u.id",
        "code": "profile_code, u.id",
    }[filters.sort]
    if where:
        source += " WHERE " + " AND ".join(where)
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute("SELECT COUNT(*)" + source, *params)
        total = cursor.fetchone()[0]
        cursor.execute(f"SELECT {USER_COLUMNS}, COALESCE(s.student_code, l.lecturer_code, m.manager_code) AS profile_code,"
                       " COALESCE(s.department_id, l.department_id) AS department_id" + source
                       + f" ORDER BY {order} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                       *params, filters.offset, filters.limit)
        items = fetch_all_dicts(cursor)
    return {"items": items, "total": total, "limit": filters.limit, "offset": filters.offset}


def next_student_number(cursor, year):
    """Serialize allocation through the unique student_code index, including an empty year."""
    return cursor.execute("""
        SELECT COALESCE(MAX(TRY_CONVERT(int, RIGHT(student_code, 5))), 0) + 1
        FROM dbo.Students WITH (UPDLOCK, HOLDLOCK)
        WHERE student_code LIKE ?
    """, f"SV{year}" + "[0-9]" * 5).fetchval()


def department_email(cursor, department_id):
    return cursor.execute("SELECT email FROM dbo.Departments WITH (HOLDLOCK) WHERE id = ?",
                          department_id).fetchval()


def next_staff_code(cursor, role):
    """Lock the role's code range, counting legacy numeric suffixes such as MGR003."""
    table = PROFILE_TABLES[role]
    column, prefix = {"Lecturer": ("lecturer_code", "GV"), "Manager": ("manager_code", "MGR")}[role]
    start = len(prefix) + 1
    number = cursor.execute(f"""
        SELECT COALESCE(MAX(TRY_CONVERT(int, SUBSTRING({column}, ?, 4))), 0) + 1
        FROM dbo.{table} WITH (UPDLOCK, HOLDLOCK)
        WHERE {column} LIKE ? AND LEN({column}) BETWEEN ? AND ?
          AND SUBSTRING({column}, ?, 4) NOT LIKE '%[^0-9]%'
    """, start, prefix + "%", start, start + 3, start).fetchval()
    return f"{prefix}{number:04d}" if number <= 9999 else None


def insert_account(cursor, data, password_hash):
    """Insert an account and obtain its generated ID.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        data: Validated account fields including role and status.
        password_hash: Encoded password hash to persist.

    Returns:
        Primary key used by the matching profile row.
    """
    cursor.execute("""INSERT INTO dbo.Users
        (email, password_hash, full_name, dob, gender, role, status)
        OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?, ?)""",
        data["email"], password_hash, data["full_name"], data.get("dob"),
        data.get("gender"), data["role"], data["status"])
    return cursor.fetchone()[0]


def insert_profile(cursor, user_id, role, profile):
    """Insert the role-specific profile using the generated account ID.

    Args:
        cursor: Open ODBC cursor owned by the account creation transaction.
        user_id: Primary key of the newly inserted user.
        role: Account role selecting the profile table and column allowlist.
        profile: Validated profile fields explicitly supplied on creation.

    Returns:
        None.
    """
    table = PROFILE_TABLES[role]
    fields = {key: value for key, value in profile.items() if key in PROFILE_FIELDS[role]}
    if role in ("Student", "Lecturer"):
        fields["personal_email"] = profile["personal_email"]
    columns = ", ".join(fields)
    placeholders = ", ".join("?" for _ in fields)
    cursor.execute(f"INSERT INTO dbo.{table} (id, {columns}) VALUES (?, {placeholders})",
                   user_id, *fields.values())


def lock_role(cursor, user_id):
    """Lock the account row with UPDLOCK and HOLDLOCK before a profile edit.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user_id: User primary key.

    Returns:
        The normalized account role, or None.
    """
    cursor.execute("SELECT role FROM dbo.Users WITH (UPDLOCK, HOLDLOCK) WHERE id = ?", user_id)
    row = cursor.fetchone()
    return row[0].title() if row else None


def patch_account(cursor, user_id, changes):
    """Update only supplied account columns on the locked account.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user_id: User primary key.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        None.
    """
    fields = {k: changes[k] for k in ("full_name", "dob", "gender", "status") if k in changes}
    if fields:
        assignments = ", ".join(f"{k} = ?" for k in fields)
        cursor.execute(f"UPDATE dbo.Users SET {assignments} WHERE id = ?", *fields.values(), user_id)


def patch_profile(cursor, user_id, role, profile):
    """Update supplied profile fields in the table selected by the account role.

    Args:
        cursor: Open ODBC cursor owned by the caller's transaction.
        user_id: User primary key.
        role: Role read from the locked account.
        profile: Validated fields for this role's profile.

    Returns:
        True when exactly one profile row was updated.
    """
    table, allowed = PROFILE_TABLES[role], PROFILE_FIELDS[role]
    fields = {k: v for k, v in profile.items() if k in allowed}
    assignments = ", ".join(f"{k} = ?" for k in fields)
    cursor.execute(f"UPDATE dbo.{table} SET {assignments} WHERE id = ?", *fields.values(), user_id)
    return cursor.rowcount == 1
