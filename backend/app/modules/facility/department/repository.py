"""SQL Server department directory and guarded writes."""

from app.shared.database.rows import fetch_one_dict
from app.shared.repository import fetch_one, fetch_page, update_row


_SELECT = "SELECT id, name, email FROM dbo.Departments"


def list_page(limit, offset):
    """Read departments in stable ID order.

    Args:
        limit: Maximum rows.
        offset: Number to skip.

    Returns:
        Department page and total.
    """
    return fetch_page(_SELECT, limit, offset)


def get_department(department_id):
    """Look up one department.

    Args:
        department_id: Department key.

    Returns:
        Department or None.
    """
    return fetch_one(_SELECT + " WHERE id = ?", department_id)


def insert(cursor, values):
    """Insert one department on the command transaction.

    Args:
        cursor: Command cursor.
        values: Validated name and nullable email.

    Returns:
        Persisted department.
    """
    return fetch_one_dict(cursor.execute("""
        INSERT INTO dbo.Departments (name, email)
        OUTPUT INSERTED.id, INSERTED.name, INSERTED.email VALUES (?, ?)
    """, values["name"], values["email"]))


def patch(cursor, department_id, changes):
    """Edit only supplied columns.

    Args:
        cursor: Command cursor.
        department_id: Department key.
        changes: Validated PATCH fields.

    Returns:
        Updated department or None.
    """
    return update_row(cursor, "Departments", ("name", "email"), department_id, changes)


def has_dependents(cursor, department_id):
    """Hold dependent ranges through deletion to prevent ON DELETE SET NULL on profiles.

    Args:
        cursor: Command cursor.
        department_id: Department key.

    Returns:
        True if any student, lecturer or course still references the department.
    """
    return cursor.execute("""
        SELECT 1 WHERE EXISTS (SELECT 1 FROM dbo.Students WITH (HOLDLOCK) WHERE department_id = ?)
            OR EXISTS (SELECT 1 FROM dbo.Lecturers WITH (HOLDLOCK) WHERE department_id = ?)
            OR EXISTS (SELECT 1 FROM dbo.Courses WITH (HOLDLOCK) WHERE department_id = ?)
    """, department_id, department_id, department_id).fetchone() is not None


def delete(cursor, department_id):
    """Delete an unreferenced department after checking dependencies in this transaction.

    Args:
        cursor: Command cursor.
        department_id: Department key.

    Returns:
        True if a row was removed.
    """
    return cursor.execute("DELETE FROM dbo.Departments OUTPUT DELETED.id WHERE id = ?", department_id).fetchone() is not None
