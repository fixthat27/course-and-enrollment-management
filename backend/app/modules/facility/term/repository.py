"""Term reads, UTC windows and transactional current-term selection."""

from app.shared.database.rows import fetch_one_dict
from app.shared.repository import PAST_TERM, delete_row, fetch_one, fetch_page, update_row


_FIELDS = ("academic_year", "semester", "course_reg_start", "course_reg_end", "class_reg_start", "class_reg_end")
_SELECT = """
    SELECT id, academic_year, semester, is_current, course_reg_start, course_reg_end,
           class_reg_start, class_reg_end,
           CASE WHEN is_current=1 AND course_reg_start <= SYSUTCDATETIME()
                AND SYSUTCDATETIME() < course_reg_end THEN 1 ELSE 0 END AS course_reg_open,
           CASE WHEN is_current=1 AND class_reg_start <= SYSUTCDATETIME()
                AND SYSUTCDATETIME() < class_reg_end THEN 1 ELSE 0 END AS class_reg_open
    FROM dbo.Terms
"""


def get_term_by_id(term_id):
    """Read a term with the current DB clock.

    Args:
        term_id: Term primary key.
    Returns:
        Term or None.
    """
    return fetch_one(_SELECT + " WHERE id = ?", term_id)


def current_period(cursor):
    """Keep the current semester stable until the new term is saved."""
    return cursor.execute("""
        SELECT academic_year, semester FROM dbo.Terms WITH (UPDLOCK, HOLDLOCK) WHERE is_current = 1
    """).fetchone()


def locked_term(cursor, term_id):
    """Serialize a term edit and read the persisted windows.

    Args:
        cursor: Transaction cursor.
        term_id: Term primary key.
    Returns:
        Term or None.
    """
    return fetch_one_dict(cursor.execute(_SELECT + " WITH (UPDLOCK,HOLDLOCK) WHERE id = ?", term_id))


def save_term(cursor, term_id, changes):
    """Write validated fields, switching current terms atomically via the procedure.

    Args:
        cursor: Transaction cursor.
        term_id: Locked record ID or None to insert.
        changes: Supplied values with naive UTC boundaries.
    Returns:
        Updated term with DB-computed availability flags.
    """
    changes = dict(changes)
    current = changes.pop("is_current", None)
    if term_id is None:
        term_id = cursor.execute("""
            INSERT dbo.Terms (academic_year, semester, course_reg_start, course_reg_end, class_reg_start, class_reg_end)
            OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?)
        """, [changes[field] for field in _FIELDS]).fetchval()
    elif changes:
        update_row(cursor, "Terms", _FIELDS, term_id, changes)
    if current is not None:
        cursor.execute("EXEC dbo.sp_SetCurrentTerm @term_id=?, @is_current=?", term_id, current)
    return locked_term(cursor, term_id)


def delete_term(term_id):
    """Delete a term subject to FK restrictions.

    Args:
        term_id: Primary key.
    Returns:
        True when deleted.
    """
    return delete_row("Terms", term_id)


def list_page(limit, offset, sort, is_current, term, archive=None):
    """Search by displayed numeric term code.

    Args:
        limit: Page size.
        offset: Rows skipped.
        sort: Year or semester first.
        is_current: Optional current flag.
        term: Optional literal fragment.
    Returns:
        Stable page and total.
    """
    predicates, params = [], []
    if archive is not None:
        predicates.append(PAST_TERM if archive else "NOT " + PAST_TERM)
    if is_current is not None:
        predicates.append("is_current = ?")
        params.append(is_current)
    if term:
        predicates.append("CHARINDEX(?, CONCAT(academic_year, semester)) > 0")
        params.append(term)
    where = " WHERE " + " AND ".join(predicates) if predicates else ""
    return fetch_page(_SELECT + " AS t" + where, limit, offset, *params, sort=sort)
