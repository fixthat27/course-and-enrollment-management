"""Run with COURSE_SQL_TESTS=1 against a local SQL Server with tempdb DDL access."""

from importlib import import_module
import os
from pathlib import Path
import re
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.courses.catalog import repository as catalog_repository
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
    courses = client.get(BASE, params={"lecturer_name": lecturer})
    assert courses.status_code == 200, courses.text
    assert [c["id"] for c in courses.json()] == [1, 2, 4]

    # Course 3 is new, course 4 already exists. Both must retain their pre-command state.
    conflict = {**payload, "course_id": ["3", "4"], "course_name": titles[2:]}
    assert client.post(f"{BASE}/lecturer-participations", json=conflict).status_code == 409
    assert [c["id"] for c in catalog_service.list_courses(lecturer_name=lecturer)] == [1, 2, 4]
    assert client.patch(detail, json=payload).status_code == 400
    patch = {**payload, "course_id": ["3"], "course_name": titles[2:3]}
    assert client.patch(detail, json=patch).json()["course_id"] == ["3"]
    deleted = client.delete(detail)
    assert deleted.status_code == 204 and not deleted.content
    assert client.get(detail).status_code == 404
    assert [c["id"] for c in catalog_service.list_courses(lecturer_name=lecturer)] == [2, 4]


def test_get_all_courses_filters_participation_by_exact_lecturer_name(db):
    lecturer = db.cursor().execute("SELECT full_name FROM dbo.Users WHERE id = ?", 7).fetchval()
    other_course_code = catalog_service.get_course(1)["course_code"]

    # Lecturer 7 participates in course 4, whose class is assigned to lecturer 6.
    courses = catalog_repository.get_all_courses(lecturer_name=lecturer)
    assert [course["id"] for course in courses] == [4]
    assert catalog_repository.get_all_courses(lecturer_name=lecturer[:-1]) == []
    assert catalog_repository.get_all_courses(lecturer_name=f"{lecturer[:-1]}%") == []
    assert catalog_repository.get_all_courses(course_code=other_course_code, lecturer_name=lecturer) == []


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


def test_create_course_checks_code_and_returns_department_name(db):
    client = TestClient(app)
    payload = {"course_code": "LAB_NEW", "title": "Database Lab", "department_id": 2, "credits": 3}
    expected_name = db.cursor().execute("SELECT name FROM dbo.Departments WHERE id = ?", 2).fetchval()

    response = client.post(BASE, json=payload)

    assert response.status_code == 201, response.text
    course = response.json()
    assert course["department_name"] == expected_name
    assert client.get(f"{BASE}/{course['id']}").json() == course
    assert db.cursor().execute(
        "SELECT department_id FROM dbo.Courses WHERE id = ?", course["id"],
    ).fetchval() == payload["department_id"]

    duplicate = client.post(BASE, json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Course code 'LAB_NEW' already exists"

    invalid = {**payload, "course_code": "LAB_BAD", "department_id": 2_147_483_647}
    assert client.post(BASE, json=invalid).status_code == 409
    assert db.cursor().execute("SELECT id FROM dbo.Courses WHERE course_code = ?", "LAB_BAD").fetchone() is None


def test_update_course_preserves_omitted_fields_and_returns_department_name(db):
    client = TestClient(app)
    path = f"{BASE}/1"
    original = client.get(path).json()
    expected_name = db.cursor().execute("SELECT name FROM dbo.Departments WHERE id = ?", 2).fetchval()

    renamed = client.patch(path, json={"title": "Updated Database Lab"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json() == {**original, "title": "Updated Database Lab"}

    updated = client.patch(path, json={"department_id": 2, "description": None})
    assert updated.status_code == 200, updated.text
    assert updated.json() == {**renamed.json(), "department_name": expected_name, "description": None}
    assert db.cursor().execute("SELECT department_id FROM dbo.Courses WHERE id = ?", 1).fetchval() == 2
    assert client.get(path).json() == updated.json()


def test_update_course_rejects_invalid_changes_without_writing(db):
    client = TestClient(app)
    path = f"{BASE}/1"
    original = client.get(path).json()
    other_code = client.get(f"{BASE}/2").json()["course_code"]

    duplicate = client.patch(path, json={"course_code": other_code})
    assert duplicate.status_code == 400
    assert duplicate.json()["detail"] == f"Course code '{other_code}' already exists"
    assert client.patch(path, json={"department_id": None}).status_code == 422
    assert client.patch(path, json={"department_id": 2_147_483_647, "title": "Rejected title"}).status_code == 400
    assert client.patch(f"{BASE}/2147483647", json={"title": "Missing course"}).status_code == 404
    assert client.get(path).json() == original


def test_catalog_term_and_offering_commands(db):
    course = catalog_service.create_course(dict(course_code="LAB_01", title="Lab [%]", credits=1, department_id=1))
    other_department = db.cursor().execute("SELECT name FROM dbo.Departments WHERE id = ?", 2).fetchval()
    courses = catalog_service.list_courses(
        course_code="LAB", course_title="Lab", department_name=course["department_name"],
    )
    assert [c["id"] for c in courses] == [course["id"]]
    assert catalog_service.list_courses(course_code="LAB", department_name=other_department) == []

    existing_offering = offering_service.get_course_offering(1)

    term = term_service.create_term({"academic_year": 2030, "semester": 1})
    term = term_service.update_term(term["id"], {"semester": 2})
    assert term["semester"] == 2
    catalog_service.update_course(course["id"], {"status": "Inactive"})
    values = {"course_id": course["id"], "term_id": term["id"]}
    with pytest.raises(ValueError, match="active courses"):
        offering_service.create_course_offering(values)
    catalog_service.update_course(course["id"], {"status": "Active"})
    offering = offering_service.create_course_offering(values)
    assert class_service.list_classes_by_offering(offering["id"]) == []
    assert offering_service.list_offerings_by_term(term["id"], course["id"]) == [offering]
    assert offering["class_count"] == 0
    assert offering_service.update_course_offering(offering["id"], {"status": "Closed"})["status"] == "Closed"
    with pytest.raises(ValueError, match="offering in use"):
        offering_service.update_course_offering(existing_offering["id"], {"term_id": term["id"]})
    assert offering_service.delete_course_offering(offering["id"])
    assert catalog_service.delete_course(course["id"])
    assert term_service.delete_term(term["id"])


def expected_offering(offering_id, course_id, term_id, status, class_count):
    course = catalog_service.get_course(course_id)
    term = term_service.get_term(term_id)
    return {
        "id": offering_id, "course_code": course["course_code"],
        "course_name": course["title"], "description": course["description"], "credits": course["credits"],
        "department_name": course["department_name"], "course_status": course["status"],
        "term": term["academic_year"] * 10 + term["semester"], "status": status, "class_count": class_count,
    }


def test_offering_detail_counts_all_classes_including_closed(db):
    cursor = db.cursor()
    empty_id = cursor.execute("""
        INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
        OUTPUT INSERTED.id VALUES (1, 2, 'Ongoing')
    """).fetchval()
    cursor.execute("""
        INSERT INTO dbo.CourseClasses
            (offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
        VALUES (1, 'EXTRA-01', 4, 'R1', 1, '13:00', '15:00', 20, 'Closed')
    """)
    client = TestClient(app)
    path = f"{BASE}/offerings"
    listing = client.get(path)
    assert listing.status_code == 200, listing.text
    items = {item["id"]: item for item in listing.json()}
    for expected in (
        expected_offering(1, 1, 1, "Open", 2),
        expected_offering(empty_id, 1, 2, "Ongoing", 0),
    ):
        response = client.get(f"{path}/{expected['id']}")
        assert response.status_code == 200, response.text
        assert response.json() == items[expected["id"]] == expected
    assert client.get(f"{path}/2147483647").status_code == 404


def test_get_offerings_combines_case_insensitive_like_filters(db):
    other_offering = db.cursor().execute("""
        INSERT INTO dbo.CourseOfferings (course_id, term_id) OUTPUT INSERTED.id VALUES (1, 2)
    """).fetchval()
    client = TestClient(app)
    cases = [
        ({"course_code": "t30"}, [1, 2, other_offering]),
        ({"course_title": "Ữ LIỆ"}, [1, 2, other_offering]),
        ({"department_name": "ÔNG NGHỆ"}, [1, 2, 3, other_offering]),
        ({"term": "025"}, [other_offering]),
        ({"course_code": "301", "course_title": "SỞ", "department_name": "Thông", "term": "261"}, [1]),
        ({"course_code": "t30", "department_name": "Điện"}, []),
    ]
    for filters, expected_ids in cases:
        response = client.get(f"{BASE}/offerings", params=filters)
        assert response.status_code == 200, response.text
        assert [item["id"] for item in response.json()] == expected_ids, filters


def test_create_and_patch_offering_return_persisted_details(db):
    client = TestClient(app)
    path = f"{BASE}/offerings"
    payload = {"course_id": 1, "term_id": 2}
    created = client.post(path, json=payload)
    assert created.status_code == 201, created.text
    offering_id = created.json()["id"]
    assert created.json() == expected_offering(offering_id, 1, 2, "Open", 0)
    assert client.post(path, json=payload).status_code == 409
    missing_course = client.post(path, json={**payload, "course_id": 0})
    assert missing_course.status_code == 409
    assert missing_course.json()["detail"] == "Course not found"

    detail = f"{path}/{offering_id}"
    moved = client.patch(detail, json={"course_id": 4, "term_id": 3})
    assert moved.status_code == 200, moved.text
    assert moved.json() == expected_offering(offering_id, 4, 3, "Open", 0)
    closed = client.patch(detail, json={"status": "Closed"})
    assert closed.status_code == 200, closed.text
    assert closed.json() == {**moved.json(), "status": "Closed"}
    assert client.patch(detail, json={"term_id": 1}).status_code == 400
    assert client.patch(detail, json={"term_id": 2147483647}).status_code == 400
    assert client.get(detail).json() == closed.json()
    assert client.patch(f"{path}/2147483647", json={"status": "Closed"}).status_code == 404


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
