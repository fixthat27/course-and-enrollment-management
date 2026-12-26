"""SQL Server queries for facility term."""

from app.shared.database.rows import fetch_one_dict
from app.shared.database.transaction import transaction
from app.shared.repository import delete_row, fetch_all, fetch_one, fetch_page, update_row


def get_all_terms() -> list[dict]:
    """Read all academic years and semesters.

    Args:
        None.

    Returns:
        Term dictionaries ordered by ascending ID.
    """
    return fetch_all("SELECT id, academic_year, semester FROM dbo.Terms ORDER BY id")


def get_term_by_id(term_id: int) -> dict | None:
    """Read the academic year and semester for one term.

    Args:
        term_id: Term primary key.

    Returns:
        The term dictionary, or None.
    """
    return fetch_one("SELECT id, academic_year, semester FROM dbo.Terms WHERE id = ?", term_id)


def create_term(term_data: dict) -> dict:
    """Insert an academic year and semester pair.

    Args:
        term_data: Academic year and semester to insert.

    Returns:
        The inserted ID, academic year and semester.
    """
    with transaction() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO dbo.Terms (academic_year, semester)
            OUTPUT INSERTED.id, INSERTED.academic_year, INSERTED.semester VALUES (?, ?)
        """, term_data["academic_year"], term_data["semester"])
        return fetch_one_dict(cursor)


def update_term(term_id: int, changes: dict) -> dict | None:
    """Update only supplied year and semester columns.

    Args:
        term_id: Term primary key.
        changes: Only the PATCH fields supplied by the caller.

    Returns:
        The updated term, or None.
    """
    with transaction() as connection:
        return update_row(connection.cursor(), "Terms", ("academic_year", "semester"), term_id, changes)


def delete_term(term_id: int) -> bool:
    """Delete a term by primary key.

    Args:
        term_id: Term primary key.

    Returns:
        True when the term was deleted.
    """
    return delete_row("Terms", term_id)


def list_page(limit, offset):
    """List terms in stable ID order.

    Args:
        limit: Maximum records.
        offset: Number to skip.

    Returns:
        Term page with the full total.
    """
    return fetch_page("SELECT id, academic_year, semester FROM dbo.Terms", limit, offset)
