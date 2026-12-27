"""Authenticated lecturer directory with an explicit public response projection."""
import json

from pydantic import BaseModel

from app.modules.courses.catalog.schemas import PublicLecturer
from app.modules.courses.utils import literal_pattern
from app.shared.http import Page, Paging, catalog_router
from app.shared.repository import fetch_page
from app.shared.types import ListSort

router = catalog_router("/lecturers", "Lecturer directory")


class CourseSummary(BaseModel):
    """Course identifiers visible in the directory."""

    course_code: str
    title: str


class LecturerItem(PublicLecturer):
    """Public lecturer contact and all participating courses."""

    courses: list[CourseSummary]


def _matches(column):
    return f"dbo.fn_RemoveVietnameseDiacritics({column}) COLLATE Vietnamese_CI_AI LIKE pattern.value"


def search_lecturers(q, limit, offset, sort: ListSort = "department"):
    sql = "SELECT id, lecturer_code, full_name, email, department_name, courses FROM dbo.vw_PublicLecturers"
    params = []
    if q:
        contact = " OR ".join(_matches(column) for column in ("full_name", "lecturer_code", "email"))
        sql += f"""
            CROSS JOIN (SELECT dbo.fn_RemoveVietnameseDiacritics(?) COLLATE Vietnamese_CI_AI AS value) pattern
            WHERE {contact} OR EXISTS (
                SELECT 1 FROM OPENJSON(courses)
                WITH (course_code nvarchar(max), title nvarchar(max)) c
                WHERE {_matches('c.course_code')} OR {_matches('c.title')}
            )
        """
        params.append(literal_pattern(q))
    page = fetch_page(sql, limit, offset, *params, sort=f"lecturer_{sort}")
    for item in page["items"]:
        item["courses"] = [] if item["courses"] is None else json.loads(item["courses"])
    return page


@router.get("", response_model=Page[LecturerItem])
def list_lecturers(paging: Paging, q: str | None = None, sort: ListSort = "department"):
    return search_lecturers(q, *paging, sort=sort)
