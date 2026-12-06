"""Run with COURSE_SQL_TESTS=1 against a local SQL Server with tempdb DDL access."""

from importlib import import_module
import os
from pathlib import Path
import re
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.courses.catalog import service as catalog_service
from app.modules.courses.offerings import service as offering_service
from app.modules.courses.participation import service as participation_service
from app.modules.facility.term import service as term_service
from app.shared import repository as course_database
from app.shared.database import transaction as db_transaction
from app.shared.database.connection import get_connection


class_service = import_module("app.modules.courses.class.service")


pytestmark = pytest.mark.skipif(os.getenv("COURSE_SQL_TESTS") != "1", reason="opt-in SQL Server tests")
SCRIPTS = Path(__file__).resolve().parents[3] / "database" / "script"
BASE = "/api/v1/courses"


@pytest.fixture
def db(monkeypatch):
    """Exercise the real DDL and commands in tempdb, rolling back even the table creation."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("USE tempdb")
        cursor.execute("SET LOCK_TIMEOUT 5000")
        cursor.execute("BEGIN TRANSACTION")
        for name in ("02_tables.sql", "03_constraints.sql", "05_data.sql"):
            for batch in re.split(r"(?im)^GO\s*$", (SCRIPTS / name).read_text(encoding="utf-8-sig")):
                if batch.strip():
                    cursor.execute(batch)
                    while cursor.nextset():
                        pass
        cursor.close()

        # Each command gets its own rollback boundary inside the test transaction.
        session = Mock()
        session.cursor = connection.cursor
        session.rollback.side_effect = lambda: connection.cursor().execute("ROLLBACK TRANSACTION course_command")

        def command_connection():
            connection.cursor().execute("SAVE TRANSACTION course_command")
            return session

        monkeypatch.setattr(db_transaction, "get_connection", command_connection)
        monkeypatch.setattr(course_database, "get_connection", lambda: session)
        yield connection
    finally:
        try:
            connection.rollback()
        finally:
            connection.close()


def test_participation_batch_and_pair_commands(db):
    client = TestClient(app)
    lecturer = db.cursor().execute("SELECT full_name FROM dbo.Users WHERE id = 7").fetchval()
    titles = [catalog_service.get_course(i)["title"] for i in (1, 2, 3, 4)]
    payload = {"lecturer": lecturer, "course_id": ["1", "2"], "course_name": titles[:2]}
    response = client.post(f"{BASE}/lecturer-participations", json=payload)
    assert response.status_code == 201, response.text
    first = response.json()
    assert first == {"id": first["id"], **payload}
    detail = f"{BASE}/lecturer-participations/{first['id']}"
    assert client.get(detail).json()["course_id"] == ["1"]
    assert [c["id"] for c in client.get(BASE, params={"lecturer_id": 7}).json()] == [1, 2, 4]
    assert [c["id"] for c in catalog_service.get_course_by_lecturer(lecturer)] == [1, 2, 4]

    # Course 3 is new, course 4 already exists. Both must retain their pre-command state.
    conflict = {**payload, "course_id": ["3", "4"], "course_name": titles[2:]}
    assert client.post(f"{BASE}/lecturer-participations", json=conflict).status_code == 409
    assert [c["id"] for c in catalog_service.list_courses(lecturer_id=7)] == [1, 2, 4]
    assert client.patch(detail, json=payload).status_code == 400
    patch = {**payload, "course_id": ["3"], "course_name": titles[2:3]}
    assert client.patch(detail, json=patch).json()["course_id"] == ["3"]
    deleted = client.delete(detail)
    assert deleted.status_code == 204 and not deleted.content
    assert client.get(detail).status_code == 404
    assert [c["id"] for c in catalog_service.list_courses(lecturer_id=7)] == [2, 4]


def test_class_assignment_and_schedule(db):
    client = TestClient(app)
    lecturer = class_service.get_course_class(1)["lecturer"]
    payload = dict(course_offering_id=1, class_code="LAB01", lecturer=lecturer, room="R1",
                   day_of_week="Monday", start_time="09:00", end_time="10:00", capacity=1)
    created = client.post(f"{BASE}/classes", json=payload)
    assert created.status_code == 201, created.text
    item = created.json()
    path = f"{BASE}/classes/{item['id']}"
    assert item["status"] == "Active" and item["day_of_week"] == "Monday"
    stored = db.cursor().execute(
        "SELECT lecturer_id, day_of_week, status FROM dbo.CourseClasses WHERE id = ?", item["id"]
    ).fetchone()
    assert tuple(stored) == (4, 1, "Open")
    assert client.patch(path, json={"start_time": "10:00"}).status_code == 400
    assert client.patch(path, json={"status": "Inactive"}).json()["status"] == "Inactive"
    assert client.get(path).json()["start_time"] == "09:00:00"
    assert client.post(f"{BASE}/classes", json={**payload, "course_offering_id": 2}).status_code == 409
    assert client.delete(path).status_code == 204
    assert client.delete(f"{BASE}/classes/1").status_code == 409
    assert client.delete(f"{BASE}/lecturer-participations/1").status_code == 409
    assert client.patch(f"{BASE}/classes/1", json={"course_offering_id": 2}).status_code == 400


def test_catalog_term_and_offering_commands(db):
    course = catalog_service.create_course(dict(course_code="LAB_01", title="Lab [%]", credits=1))
    assert [c["id"] for c in catalog_service.list_courses(q="[%]", department_id=1)] == [course["id"]]
    assert catalog_service.list_courses(q="LAB_", department_id=2) == []
    term = term_service.create_term({"academic_year": 2030, "semester": 1})
    assert term_service.update_term(term["id"], {"semester": 2})["semester"] == 2
    catalog_service.update_course(course["id"], {"status": "Inactive"})
    values = dict(course_id=course["id"], term_id=term["id"])
    with pytest.raises(ValueError, match="active courses"):
        offering_service.create_course_offering(values)
    catalog_service.update_course(course["id"], {"status": "Active"})
    offering = offering_service.create_course_offering(values)
    assert class_service.list_classes_by_offering(offering["id"]) == []
    assert offering_service.list_offerings_by_term(term["id"], course["id"])[0]["class_count"] == 0
    assert offering_service.update_course_offering(offering["id"], {"status": "Closed"})["status"] == "Closed"
    with pytest.raises(ValueError, match="offering in use"):
        offering_service.update_course_offering(1, {"term_id": term["id"]})
    assert offering_service.delete_course_offering(offering["id"])
    assert catalog_service.delete_course(course["id"])
    assert term_service.delete_term(term["id"])


def test_assignment_and_capacity_with_existing_enrollments(db):
    # Seed class 4 has an enrollment and both lecturers 6 and 7 participate in its course.
    other = db.cursor().execute("SELECT full_name FROM dbo.Users WHERE id = 7").fetchval()
    with pytest.raises(ValueError, match="with enrollments"):
        class_service.update_course_class(4, {"lecturer": other})
    count = db.cursor().execute("""
        SELECT COUNT(*) FROM dbo.StudentEnrollments AS e
        JOIN dbo.StudentClassRequests AS r ON r.id = e.class_request_id WHERE r.class_id = 1
    """).fetchval()
    assert count > 1
    with pytest.raises(ValueError, match="Cannot verify this reduction"):
        class_service.update_course_class(1, {"capacity": count - 1})
    assert class_service.update_course_class(1, {"capacity": count})["capacity"] == count


def test_participation_rejects_invalid_catalog_titles_and_ambiguous_names(db):
    lecturer = db.cursor().execute("SELECT full_name FROM dbo.Users WHERE id = 7").fetchval()
    payload = {"lecturer": lecturer, "course_id": ["1"], "course_name": ["Wrong title"]}
    with pytest.raises(ValueError, match="do not match"):
        participation_service.create_lecturer_course_participation(payload)
    db.cursor().execute("UPDATE dbo.Users SET full_name = ? WHERE id = 5", lecturer)
    payload["course_name"] = [catalog_service.get_course(1)["title"]]
    with pytest.raises(ValueError, match="multiple accounts"):
        participation_service.create_lecturer_course_participation(payload)
    with pytest.raises(ValueError, match="multiple accounts"):
        catalog_service.get_course_by_lecturer(lecturer)
