"""Run with COURSE_SQL_TESTS=1 against an empty local CEM_Courses_Test database."""

from importlib import import_module
import os
from pathlib import Path
import re
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.shared.config import DB_NAME, DB_SERVER
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository as identity_repository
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
    """Exercise real DDL in a dedicated empty local database, rolling back all tests."""
    if DB_NAME != "CEM_Courses_Test" or DB_SERVER.lower().split("\\")[0] not in {".", "localhost", "127.0.0.1"}:
        pytest.fail("Use the dedicated local CEM_Courses_Test database")
    connection = get_connection()
    try:
        cursor = connection.cursor()
        if cursor.execute("SELECT DB_NAME()").fetchval() != "CEM_Courses_Test":
            pytest.fail("Connected to the wrong database")
        if cursor.execute("SELECT COUNT(*) FROM sys.tables").fetchval():
            pytest.fail("CEM_Courses_Test must be empty")
        cursor.execute("SET QUOTED_IDENTIFIER ON")
        cursor.execute("SET LOCK_TIMEOUT 5000")
        cursor.execute("BEGIN TRANSACTION")
        for name in ("02_tables.sql", "03_constraints.sql", "04_indexes.sql", "05_data.sql"):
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
        monkeypatch.setattr(identity_repository, "get_connection", lambda: session)
        yield connection
    finally:
        try:
            connection.rollback()
        finally:
            connection.close()


def authorized_client(user_id=1):
    return TestClient(app, headers={"Authorization": f"Bearer {create_access_token(user_id)}"})


def test_participation_batch_and_pair_commands(db):
    client = authorized_client()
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
    assert client.patch(detail, json=payload).status_code == 422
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
    client = authorized_client()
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
    assert client.patch(path, json={"start_time": "10:00"}).status_code == 422
    assert client.patch(path, json={"status": "Inactive"}).json()["status"] == "Inactive"
    assert client.get(path).json()["start_time"] == "09:00:00"
    assert client.post(f"{BASE}/classes", json={**payload, "course_offering_id": 2}).status_code == 409
    assert client.delete(path).status_code == 204
    assert client.delete(f"{BASE}/classes/1").status_code == 409
    assert client.delete(f"{BASE}/lecturer-participations/1").status_code == 409
    assert client.patch(f"{BASE}/classes/1", json={"course_offering_id": 2}).status_code == 409


def test_create_course_checks_code_and_returns_department_name(db):
    client = authorized_client()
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
    assert duplicate.json()["error"]["message"] == "Course code 'LAB_NEW' already exists"

    invalid = {**payload, "course_code": "LAB_BAD", "department_id": 2_147_483_647}
    assert client.post(BASE, json=invalid).status_code == 404
    assert db.cursor().execute("SELECT id FROM dbo.Courses WHERE course_code = ?", "LAB_BAD").fetchone() is None


def test_update_course_preserves_omitted_fields_and_returns_department_name(db):
    client = authorized_client()
    path = f"{BASE}/1"
    original = client.get(path).json()
    expected_name = db.cursor().execute("SELECT name FROM dbo.Departments WHERE id = ?", 2).fetchval()

    renamed = client.patch(path, json={"title": "Updated Database Lab"})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json() == {**original, "title": "Updated Database Lab"}

    updated = client.patch(path, json={"department_id": 2, "description": None})
    assert updated.status_code == 200, updated.text
    assert updated.json() == {**renamed.json(), "department_name": expected_name, "department_id": 2, "description": None}
    assert db.cursor().execute("SELECT department_id FROM dbo.Courses WHERE id = ?", 1).fetchval() == 2
    assert client.get(path).json() == updated.json()


def test_update_course_rejects_invalid_changes_without_writing(db):
    client = authorized_client()
    path = f"{BASE}/1"
    original = client.get(path).json()
    other_code = client.get(f"{BASE}/2").json()["course_code"]

    duplicate = client.patch(path, json={"course_code": other_code})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["message"] == f"Course code '{other_code}' already exists"
    assert client.patch(path, json={"department_id": None}).status_code == 422
    assert client.patch(path, json={"department_id": 2_147_483_647, "title": "Rejected title"}).status_code == 404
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
        "course_id": course_id, "department_id": course["department_id"], "term_id": term_id,
        "academic_year": term["academic_year"], "semester": term["semester"],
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
    client = authorized_client()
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
    client = authorized_client()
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
    client = authorized_client()
    path = f"{BASE}/offerings"
    payload = {"course_id": 1, "term_id": 2}
    created = client.post(path, json=payload)
    assert created.status_code == 201, created.text
    offering_id = created.json()["id"]
    assert created.json() == expected_offering(offering_id, 1, 2, "Open", 0)
    assert client.post(path, json=payload).status_code == 409
    missing_course = client.post(path, json={**payload, "course_id": 2147483647})
    assert missing_course.status_code == 404
    assert missing_course.json()["error"]["message"] == "Course not found"

    detail = f"{path}/{offering_id}"
    moved = client.patch(detail, json={"course_id": 4, "term_id": 3})
    assert moved.status_code == 200, moved.text
    assert moved.json() == expected_offering(offering_id, 4, 3, "Open", 0)
    closed = client.patch(detail, json={"status": "Closed"})
    assert closed.status_code == 200, closed.text
    assert closed.json() == {**moved.json(), "status": "Closed"}
    assert client.patch(detail, json={"term_id": 1}).status_code == 409
    assert client.patch(detail, json={"term_id": 2147483647}).status_code == 404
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
    with pytest.raises(ValueError, match="Capacity cannot be lower"):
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


MANAGER = "/api/v1/manager"


def check_error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code


def test_manager_catalog_to_assignment_and_removal(db):
    client = authorized_client()

    def create(path, **payload):
        response = client.post(MANAGER + path, json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    department = create("/departments", name="Test lab", email="lab@example.org")
    dept = f"{MANAGER}/departments/{department['id']}"
    assert client.patch(dept, json={"email": None}).json()["email"] is None
    check_error(client.post(MANAGER + "/departments", json={"name": "Test lab"}), 409, "DUPLICATE_RESOURCE")
    term = create("/terms", academic_year=2040, semester=1)
    period = f"{MANAGER}/terms/{term['id']}"
    assert client.patch(period, json={"semester": 2}).json()["semester"] == 2
    course = create("/courses", course_code="DEMO", title="Test", credit=3, department_id=department["id"])
    assert course["credit"] == 3
    catalog = f"{MANAGER}/courses/{course['id']}"
    assert client.patch(catalog, json={"credit": 4}).json()["credit"] == 4
    offering = create("/offerings", course_id=course["id"], term_id=term["id"])
    assert offering["term_id"] == term["id"] and offering["credits"] == 4
    parent = f"{MANAGER}/offerings/{offering['id']}"
    participants = f"/courses/{course['id']}/lecturers"
    payload = dict(offering_id=offering["id"], class_code="TEST-GROUP-1", lecturer_id=4,
                   room="R1", day_of_week=2, start_time="07:00", end_time="09:00:00", capacity=25)
    check_error(client.post(MANAGER + "/classes", json=payload), 409, "LECTURER_NOT_PARTICIPATING")
    check_error(client.post(MANAGER + participants, json={"lecturer_id": 8}), 409, "LECTURER_INACTIVE")
    for lecturer in (4, 5):
        create(participants, lecturer_id=lecturer)
    check_error(client.post(MANAGER + participants, json={"lecturer_id": 4}), 409, "PARTICIPATION_EXISTS")
    pairs = client.get(MANAGER + participants).json()
    assert pairs["total"] == 2 and all(item["eligible"] for item in pairs["items"])
    section = create("/classes", **payload)
    path = f"{MANAGER}/classes/{section['id']}"
    assert section["remaining_seats"] == 25 and section["enrolled_count"] == 0
    assert client.patch(path, json={"capacity": 15}).json()["remaining_seats"] == 15
    for _ in range(2):
        assigned = client.put(path + "/lecturer", json={"lecturer_id": 5})
        assert assigned.json()["lecturer_id"] == 5
    check_error(client.delete(MANAGER + participants + "/5"), 409, "PARTICIPATION_IN_USE")
    check_error(client.delete(parent), 409, "RESOURCE_IN_USE")
    check_error(client.delete(dept), 409, "RESOURCE_IN_USE")
    assert client.get(path).json()["lecturer_id"] == 5
    for url in (path, MANAGER + participants + "/4", MANAGER + participants + "/5", parent, catalog, period, dept):
        response = client.delete(url)
        assert response.status_code == 204 and not response.content, (url, response.text)


def test_manager_existing_enrollments_protect_lecturer_capacity_and_times(db):
    client = authorized_client()
    path = MANAGER + "/classes/1"
    current = client.get(path).json()
    for prefix in (MANAGER, BASE):
        check_error(client.patch(prefix + "/classes/1", json={"capacity": 2}), 409, "CAPACITY_TOO_SMALL")
        check_error(client.patch(prefix + "/classes/1", json={"start_time": "07:30"}), 409, "RESOURCE_IN_USE")
    check_error(client.patch(path, json={"day_of_week": 5}), 409, "RESOURCE_IN_USE")
    assert client.get(path).json() == current
    # Dropped still occupies the seat and protects this class.
    dropped = MANAGER + "/classes/4"
    assert client.get(dropped).json()["enrolled_count"] == 1
    check_error(client.put(dropped + "/lecturer", json={"lecturer_id": 7}), 409, "CLASS_ASSIGNMENT_LOCKED")
    assert client.put(dropped + "/lecturer", json={"lecturer_id": 6}).status_code == 200


def test_department_cannot_silently_clear_a_profile(db):
    client = authorized_client()
    department_id = client.post(MANAGER + "/departments", json={"name": "Profile only"}).json()["id"]
    db.cursor().execute("UPDATE dbo.Students SET department_id = ? WHERE id = 9", department_id)
    check_error(client.delete(f"{MANAGER}/departments/{department_id}"), 409, "RESOURCE_IN_USE")
    assert db.cursor().execute("SELECT department_id FROM dbo.Students WHERE id = 9").fetchval() == department_id


def test_catalog_auth_visibility_and_paging(db):
    client = authorized_client()
    for uri in ("courses", "offerings", "terms", "departments", "classes"):
        path = MANAGER + "/" + uri
        page = client.get(path, params={"limit": 1}).json()
        assert len(page["items"]) == 1 and page["total"] > 1
        assert client.get(path, params={"offset": 500}).json() == {
            "items": [], "total": page["total"], "offset": 500, "limit": 20,
        }
    assert client.patch(MANAGER + "/courses/1", json={"status": "Inactive"}).status_code == 200
    assert client.patch(MANAGER + "/offerings/2", json={"status": "Closed"}).status_code == 200
    for user_id in (4, 9):
        reader = authorized_client(user_id)
        for name in ("departments", "terms"):
            assert reader.get("/api/v1/" + name).json()["total"] > 0
        check_error(reader.patch(BASE + "/classes/1", json={"capacity": 1}), 403, "FORBIDDEN")
        check_error(reader.get(MANAGER + "/classes"), 403, "FORBIDDEN")
        assert reader.get(BASE + "/1").status_code == 404
        assert reader.get(BASE + "/offerings/2").status_code == 404
        assert {row["id"] for row in reader.get(BASE + "/offerings").json()} == {3, 4, 5}
        assert not reader.get(BASE, params={"q": "IT3011"}).json()
    assert client.get(BASE + "/1").json()["status"] == "Inactive"
    assert client.get(BASE + "/classes/1").json()["capacity"] == 60


def test_invalid_assignment_and_offering_edits_are_atomic(db):
    client = authorized_client()
    path = MANAGER + "/classes"
    payload = dict(offering_id=1, class_code="LAB-SQL-TEST", lecturer_id=4,
                   room="Lab", day_of_week=3, start_time="09:00", end_time="10:00", capacity=5)
    created = client.post(path, json=payload)
    assert created.status_code == 201
    detail = f"{path}/{created.json()['id']}"
    for lecturer, status, code in [(8, 409, "LECTURER_INACTIVE"), (5, 409, "LECTURER_NOT_PARTICIPATING"),
                                    (9, 404, "RESOURCE_NOT_FOUND")]:
        check_error(client.put(detail + "/lecturer", json={"lecturer_id": lecturer}), status, code)
    check_error(client.patch(detail, json={"end_time": "08:00"}), 422, "VALIDATION_ERROR")
    assert client.get(detail).json() == created.json()
    offering = client.post(MANAGER + "/offerings", json={"course_id": 1, "term_id": 3}).json()
    assert client.patch(MANAGER + "/courses/2", json={"status": "Inactive"}).status_code == 200
    parent = f"{MANAGER}/offerings/{offering['id']}"
    check_error(client.patch(parent, json={"course_id": 2}), 409, "COURSE_INACTIVE")
    assert client.get(parent).json() == offering
