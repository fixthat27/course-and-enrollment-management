"""Run with COURSE_SQL_TESTS=1 against an empty local CEM_Courses_Test database."""

from importlib import import_module
import os
from pathlib import Path
import re
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest
import pyodbc

from app.main import app
from app.shared.config import DB_NAME, DB_SERVER
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository as identity_repository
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
def db(monkeypatch, request):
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
        if getattr(request, "param", None) == "pre_upgrade":
            # Historical columns used by the migration, without duplicating the entire old DDL.
            cursor.execute("""
                CREATE TABLE dbo.Lecturers (id INT PRIMARY KEY);
                CREATE TABLE dbo.Students (id INT PRIMARY KEY);
                CREATE TABLE dbo.Terms (id INT PRIMARY KEY, academic_year INT, semester INT);
                CREATE TABLE dbo.Courses (id INT PRIMARY KEY, course_code VARCHAR(10) UNIQUE);
                INSERT dbo.Terms VALUES (1,2025,1),(2,2026,1);
                INSERT dbo.Courses VALUES (1,'ONE'),(2,'TWO');
            """)
            remaining = (SCRIPTS / "02_tables.sql").read_text().split("CREATE TABLE dbo.CourseOfferings")[1]
            for batch in re.split(r"(?im)^GO\s*$", "CREATE TABLE dbo.CourseOfferings" + remaining):
                if batch.strip():
                    cursor.execute(batch)
            yield connection
            return
        for name in (
            "02_tables.sql", "03_constraints.sql", "04_indexes.sql", "catalog_fixture.sql",
            "06_functions.sql", "07_views.sql",
            "08_procedures_triggers.sql", "09_reports_analytics.sql",
        ):
            # These regression cases rely on specific IDs, empty classes and legacy titles.
            path = Path(__file__).with_name(name) if name == "catalog_fixture.sql" else SCRIPTS / name
            for batch in re.split(r"(?im)^GO\s*$", path.read_text(encoding="utf-8-sig")):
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
    def participating_ids():
        return [r[0] for r in db.cursor().execute(
            "SELECT course_id FROM dbo.LecturersCourseParticipations WHERE lecturer_id=? ORDER BY course_id", 7
        )]

    assert participating_ids() == [1, 2, 4]

    # Course 3 is new, course 4 already exists. Both must retain their pre-command state.
    conflict = {**payload, "course_id": ["3", "4"], "course_name": titles[2:]}
    assert client.post(f"{BASE}/lecturer-participations", json=conflict).status_code == 409
    assert participating_ids() == [1, 2, 4]
    assert client.patch(detail, json=payload).status_code == 422
    patch = {**payload, "course_id": ["3"], "course_name": titles[2:3]}
    assert client.patch(detail, json=patch).json()["course_id"] == ["3"]
    deleted = client.delete(detail)
    assert deleted.status_code == 204 and not deleted.content
    assert client.get(detail).status_code == 404
    assert participating_ids() == [2, 4]


def test_public_lecturers_include_active_participants_only(db):
    client = authorized_client(9)
    response = client.get(BASE + "/4/lecturers")
    assert response.status_code == 200, response.text
    contacts = response.json()["items"]
    assert {r["lecturer_code"] for r in contacts} == {"GV2001", "GV4001"}
    assert set(contacts[0]) == {"lecturer_code", "full_name", "email", "department_name"}
    assert "GV3001" not in client.get(BASE + "/5/lecturers").text
    assert client.get(BASE + "/20/lecturers").status_code == 404


def test_class_assignment_and_schedule(db):
    client = authorized_client()
    lecturer = class_service.get_course_class(1)["lecturer"]
    payload = dict(course_offering_id=1, class_code="LAB01", lecturer=lecturer, room="R1",
                   day_of_week="Monday", start_time="09:20", end_time="10:05", capacity=1)
    created = client.post(f"{BASE}/classes", json=payload)
    assert created.status_code == 201, created.text
    item = created.json()
    path = f"{BASE}/classes/{item['id']}"
    assert item["status"] == "Active" and item["day_of_week"] == "Monday"
    stored = db.cursor().execute(
        "SELECT lecturer_id, day_of_week, status FROM dbo.CourseClasses WHERE id = ?", item["id"]
    ).fetchone()
    assert tuple(stored) == (4, 1, "Open")
    assert client.patch(path, json={"start_time": "10:05"}).status_code == 422
    assert client.patch(path, json={"status": "Inactive"}).json()["status"] == "Inactive"
    assert client.get(path).json()["start_time"] == "09:20:00"
    assert client.post(f"{BASE}/classes", json={**payload, "course_offering_id": 2}).status_code == 409
    assert client.delete(path).status_code == 204
    assert client.delete(f"{BASE}/classes/1").status_code == 409
    assert client.delete(f"{BASE}/lecturer-participations/1").status_code == 409
    assert client.patch(f"{BASE}/classes/1", json={"course_offering_id": 2}).status_code == 409


def test_create_course_checks_code_and_returns_department_name(db):
    client = authorized_client()
    payload = {"course_code": "LAB_NEW", "title": "Database Lab", "department_id": 2, "credits": 3, "progress_weight": 0.4, "final_weight": 0.6}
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
    course = catalog_service.create_course(dict(course_code="LAB_01", title="Lab [%]", credits=1, progress_weight=0.4, final_weight=0.6, department_id=1))
    other_department = db.cursor().execute("SELECT name FROM dbo.Departments WHERE id = ?", 2).fetchval()
    courses = catalog_service.list_courses(
        course_code="LAB", course_title="Lab", department_name=course["department_name"],
    )
    assert [c["id"] for c in courses] == [course["id"]]
    assert catalog_service.list_courses(course_code="LAB_01", department_name=other_department) == []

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
        "is_current": term["is_current"], "term": term["academic_year"] * 10 + term["semester"], "status": status, "class_count": class_count,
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
        expected_offering(1, 1, 1, "Open", 6),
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
        ({"course_code": "t30"}, [1, other_offering, 2]),
        ({"course_title": "DATA"}, [1, other_offering, 2]),
        ({"department_name": "TECHNOLOGY", "course_code": "IT"}, [1, other_offering, 2, 3]),
        ({"term": "025", "course_code": "IT"}, [other_offering]),
        ({"course_code": "301", "course_title": "BASE", "department_name": "Information", "term": "261"}, [1]),
        ({"course_code": "t30", "department_name": "Electrical"}, []),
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
    course = create("/courses", course_code="DEMO", title="Test", credit=3, progress_weight=0.4, final_weight=0.6, department_id=department["id"])
    assert course["credit"] == 3
    catalog = f"{MANAGER}/courses/{course['id']}"
    assert client.patch(catalog, json={"credit": 4}).json()["credit"] == 4
    offering = create("/offerings", course_id=course["id"], term_id=term["id"])
    assert offering["term_id"] == term["id"] and offering["credits"] == 4
    parent = f"{MANAGER}/offerings/{offering['id']}"
    participants = f"/courses/{course['id']}/lecturers"
    payload = dict(offering_id=offering["id"], class_code="TEST-GROUP-1", lecturer_id=4,
                   room="R1", day_of_week=2, start_time="06:45", end_time="09:10:00", capacity=25)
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


def all_items(client, path, **params):
    rows = []
    while True:
        response = client.get(path, params={**params, "limit": 100, "offset": len(rows)})
        assert response.status_code == 200, response.text
        page = response.json()
        rows.extend(page["items"])
        if len(rows) == page["total"]:
            return rows
        assert page["items"] and len(rows) < page["total"]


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
        assert {row["id"] for row in reader.get(BASE + "/offerings").json()} == set(range(3, 20)) | set(range(1001, 1151))
        assert not reader.get(BASE, params={"q": "IT3011"}).json()
    assert client.get(BASE + "/1").json()["status"] == "Inactive"
    assert client.get(BASE + "/classes/1").json()["capacity"] == 60


def test_invalid_assignment_and_offering_edits_are_atomic(db):
    client = authorized_client()
    path = MANAGER + "/classes"
    payload = dict(offering_id=1, class_code="LAB-SQL-TEST", lecturer_id=4,
                   room="Lab", day_of_week=3, start_time="09:20", end_time="10:05", capacity=5)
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


def test_generated_student_codes_and_account_filters(db, monkeypatch):
    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", Mock())
    from app.modules.identity.validations import admission_year_now

    client = authorized_client()
    year = admission_year_now()
    for number in (1, 2):
        response = client.post(MANAGER + "/users", json={
            "personal_email": f"new{number}@example.org", "full_name": "New student",
        })
        assert response.status_code == 201, response.text
        profile = response.json()["profile"]
        assert response.json()["status"] == "Active" and profile["status"] == "Undergraduate"
        assert profile["admission_year"] == year
        assert profile["student_code"] == f"SV{year}{number:05d}"
    for archive in (True, False):
        result = client.get(MANAGER + "/users", params={"archive": archive}).json()
        assert result["total"] and all((u["status"] != "Active") == archive for u in result["items"])


def test_future_terms_defaults_and_archives(db):
    client = authorized_client()
    path = MANAGER + "/terms"
    for year, semester in ((2025, 3), (2026, 1)):
        check_error(client.post(path, json=dict(academic_year=year, semester=semester)), 422, "VALIDATION_ERROR")
    data = dict(academic_year=2026, semester=2, course_reg_start="2026-07-31T21:07:00+07:00",
                course_reg_end="2026-08-01T00:13:00+07:00", class_reg_start="2026-08-01T07:16:00+07:00",
                class_reg_end="2026-08-01T07:43:00+07:00")
    for bad in ("07:43:00", "07:15:01"):
        check_error(client.post(path, json={**data, "class_reg_start": f"2026-08-01T{bad}+07:00"}),
                    422, "VALIDATION_ERROR")
    response = client.post(path, json=data)
    assert response.status_code == 201, response.text
    future = response.json()
    assert future["course_reg_start"] == "2026-07-31T14:07:00Z"
    assert future["course_reg_end"] == "2026-07-31T17:13:00Z"
    assert future["class_reg_start"] == "2026-08-01T00:16:00Z"
    assert future["class_reg_end"] == "2026-08-01T00:43:00Z"
    edited = client.patch(f"{path}/{future['id']}", json={"class_reg_end": "2026-08-01T07:47:00+07:00"})
    assert edited.json()["class_reg_end"] == "2026-08-01T00:47:00Z"
    course = client.post(MANAGER + "/courses", json=dict(course_code="DEFAULT", title="Defaults",
                         department_id=1, credit=3)).json()
    assert course["status"] == "Active" and course["progress_weight"] == course["final_weight"] == 0.5
    offering = client.post(MANAGER + "/offerings", json={"course_id": course["id"], "term_id": future["id"]}).json()
    for resource, flag in (("terms", "archive"), ("courses", "inactive_only"),
                           ("offerings", "archive"), ("classes", "archive")):
        def ids(params):
            return {row["id"] for row in all_items(client, MANAGER + "/" + resource, **params)}
        active, old = ids({flag: False}), ids({flag: True})
        assert not active & old and active | old == ids({})
        if resource == "terms":
            assert active == {1, future["id"]} and old == set(range(2, 289))
        if resource == "offerings":
            assert offering["id"] in active


def test_lecturer_overlap_and_minute_precision(db):
    client = authorized_client()
    path = MANAGER + "/classes"
    assert client.post(MANAGER + "/courses/1/lecturers", json={"lecturer_id": 5}).status_code == 201
    data = dict(offering_id=1, class_code="AM1", lecturer_id=4, room="A", day_of_week=7,
                start_time="06:45", end_time="07:30", capacity=20)

    def create(code, **changes):
        return client.post(path, json={**data, "class_code": code, **changes})

    assert create("AM1").status_code == 201
    check_error(create("INVALID", start_time="07:30"), 422, "VALIDATION_ERROR")
    check_error(create("OVERLAP", end_time="08:15"), 409, "SCHEDULE_CONFLICT")
    check_error(create("SECONDS", end_time="07:30:01"), 422, "VALIDATION_ERROR")
    check_error(create("CLASH", start_time="06:46"), 409, "SCHEDULE_CONFLICT")
    free = create("FREE", start_time="11:47", end_time="12:23")
    assert free.status_code == 201, free.text
    edited = client.patch(f"{path}/{free.json()['id']}", json={"end_time": "12:29"})
    assert edited.json()["end_time"] == "12:29:00"
    assert create("PM", start_time="12:30", end_time="17:30").status_code == 201
    assert create("EVE", start_time="17:45", end_time="19:15").status_code == 201
    adjacent = create("AM2", start_time="07:30", end_time="08:15").json()
    check_error(client.patch(f"{path}/{adjacent['id']}", json={"start_time": "06:45"}), 409, "SCHEDULE_CONFLICT")
    other = create("AM3", lecturer_id=5).json()
    url = f"{path}/{other['id']}"
    check_error(client.put(url + "/lecturer", json={"lecturer_id": 4}), 409, "SCHEDULE_CONFLICT")
    assert client.get(url).json()["lecturer_id"] == 5


def test_seed_integrity_and_demo_states(db):
    cursor = db.cursor()
    assert cursor.execute("SELECT * FROM dbo.vw_IntegrityIssues").fetchall() == []
    assert cursor.execute("SELECT COUNT(*) FROM dbo.Terms WHERE is_current=1").fetchval() == 1
    counts = {
        "Departments": 305, "Users": 946, "Managers": 303, "Lecturers": 306, "Students": 337,
        "Terms": 288, "Courses": 320, "CourseOfferings": 340, "LecturersCourseParticipations": 338,
        "CourseClasses": 346, "StudentCourseRequests": 433, "StudentClassRequests": 429,
        "StudentEnrollments": 427,
    }
    for table, expected in counts.items():
        assert cursor.execute(f"SELECT COUNT(*) FROM dbo.{table}").fetchval() == expected, table
    assert cursor.execute("""
        SELECT COUNT(DISTINCT full_name) FROM dbo.Users WHERE id > 1000
    """).fetchval() == 900
    assert cursor.execute("""
        SELECT COUNT(*) FROM dbo.Users WHERE full_name IN (N'Nguyễn Minh Khôi', N'Amelia Parker')
    """).fetchval() == 2
    assert cursor.execute("""
        SELECT COUNT(*) FROM dbo.Students s
        JOIN dbo.StudentCourseRequests cr ON cr.student_id=s.id
        JOIN dbo.StudentClassRequests r ON r.course_request_id=cr.id AND r.student_id=s.id
        JOIN dbo.StudentEnrollments e ON e.class_request_id=r.id AND e.course_request_id=cr.id
        JOIN dbo.CourseClasses cl ON cl.id=r.class_id AND cl.offering_id=cr.offering_id
        JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
        JOIN dbo.LecturersCourseParticipations p ON p.lecturer_id=cl.lecturer_id AND p.course_id=o.course_id
        WHERE s.id > 3000 AND cr.status='Locked' AND r.status='Locked'
    """).fetchval() == 300
    assert [tuple(row) for row in cursor.execute("""
        SELECT enrolled_count, remaining_seats FROM dbo.vw_ReportClassCapacity
        WHERE class_id IN (41,42,43) ORDER BY class_id
    """)] == [(0,25),(1,1),(1,0)]
    assert [tuple(row) for row in cursor.execute("""
        SELECT b.class_code, IIF(b.start_time < a.end_time AND a.start_time < b.end_time,1,0)
        FROM dbo.CourseClasses a JOIN dbo.CourseClasses b ON b.day_of_week=a.day_of_week
        JOIN dbo.CourseOfferings oa ON oa.id=a.offering_id
        JOIN dbo.CourseOfferings ob ON ob.id=b.offering_id AND ob.term_id=oa.term_id
        WHERE a.class_code='IT3011-01' AND b.class_code IN ('IT3020-02','IT3020-03')
          AND a.status='Open' AND b.status='Open' AND oa.course_id<>ob.course_id
        ORDER BY b.class_code
    """)] == [('IT3020-02',1),('IT3020-03',0)]
    assert cursor.execute("SELECT COUNT(*) FROM dbo.vw_ReportCourseDemand WHERE previous_enrolled > 0").fetchval()
    assert cursor.execute("SELECT COUNT(*) FROM dbo.vw_ReportLecturerWorkload WHERE class_count = 0").fetchval()
    assert cursor.execute("SELECT COUNT(*) FROM dbo.vw_ReportGradeRankings WHERE score_rank > 1").fetchval()
    assert cursor.execute("SELECT COUNT(*) FROM dbo.vw_ReportGradeStatistics WHERE graded > 1").fetchval()


def test_term_switch_windows_and_archives(db):
    client = authorized_client()
    path = MANAGER + "/terms/2"
    body = {"is_current": True, "course_reg_start": "2026-01-01T07:00:00+07:00",
            "course_reg_end": "2026-01-02T07:00:00+07:00"}
    response = client.patch(path, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["course_reg_start"] == "2026-01-01T00:00:00Z"
    assert [r["id"] for r in client.get(MANAGER + "/terms?is_current=true").json()["items"]] == [2]
    assert client.patch(path, json={"course_reg_end": None}).status_code == 422
    assert client.patch(path, json={"course_reg_end": body["course_reg_start"]}).status_code == 422
    assert client.patch(path, json={"course_reg_start": None, "course_reg_end": None}).json()["course_reg_open"] is False
    assert authorized_client(9).get(BASE + "/offerings").json() == []
    assert client.get(MANAGER + "/terms?sort=semester").json()["items"][0]["semester"] == 3
    assert client.get(MANAGER + "/terms?term=20261").json()["total"] == 1
    assert client.get(MANAGER + "/classes?archive=true&q=IT3011").json()["total"] == 1
    assert client.get(MANAGER + "/offerings?archive=true&q=LAB6").json()["total"] == 2
    assert client.get(MANAGER + "/classes", params={"q": "%"}).json()["total"] == 0
    assert client.get(MANAGER + "/courses?inactive_only=true").json()["total"] == 1
    assert client.get(MANAGER + "/classes?is_current=false").json()["total"] > 0


def test_weights_and_priority(db):
    client = authorized_client()
    changes = {"progress_weight": 0, "final_weight": 1}
    assert client.get(MANAGER + "/courses/1").json()["weights_locked"]
    for base in (BASE, MANAGER + "/courses"):
        check_error(client.patch(base + "/1", json=changes), 409, "RESOURCE_IN_USE")
        check_error(client.patch(base + "/5", json=changes), 409, "RESOURCE_IN_USE")
    check_error(client.patch(BASE + "/5", json={"progress_weight": 0.5}), 409, "RESOURCE_IN_USE")
    rows = authorized_client(9).get(BASE + "/offerings").json()
    assert all(row["is_current"] for row in rows)
    assert [r["department_id"] == 1 for r in rows] == sorted([r["department_id"] == 1 for r in rows], reverse=True)
    assert authorized_client(9).get(BASE, params={"q":"_"}).json() == []


def test_weights_fixed_from_creation_until_unreferenced_course_is_deleted(db):
    client = authorized_client()
    path = MANAGER + "/courses"
    payload = dict(course_code="FIXED", title="Original", credit=3, department_id=1,
                   progress_weight=0.4, final_weight=0.6)
    first = client.post(path, json=payload)
    assert first.status_code == 201 and first.json()["weights_locked"]
    item = f"{path}/{first.json()['id']}"
    changed = dict(progress_weight=0.2, final_weight=0.8)
    check_error(client.patch(item, json={**changed, "title": "Rejected"}), 409, "RESOURCE_IN_USE")
    assert client.get(item).json() == first.json()
    assert client.patch(item, json={"progress_weight": 0.4, "title": "Allowed"}).json()["title"] == "Allowed"
    assert client.delete(item).status_code == 204
    second = client.post(path, json={**payload, **changed})
    assert second.status_code == 201 and second.json()["id"] != first.json()["id"]
    assert second.json()["progress_weight"] == 0.2
    check_error(client.delete(path + "/1"), 409, "RESOURCE_IN_USE")


def test_report_pages(db):
    client = authorized_client()
    for key in ("class-capacity", "course-demand", "enrollments", "lecturer-workload",
                "grade-statistics", "grade-rankings"):
        url = MANAGER + "/reports/" + key
        result = client.get(url, params={"term_id":2, "limit":1})
        assert result.status_code == 200, result.text
        assert len(result.json()["items"]) == 1 and result.json()["total"] > 1
        empty = client.get(url, params={"term_id":2,"offset":999}).json()
        assert not empty["items"] and empty["total"] == result.json()["total"]
    stats = all_items(client, MANAGER + "/reports/grade-statistics", term_id=1)
    first = next(item for item in stats if item["class_id"] == 1)
    assert first["average"] == first["median"] == 9.25
    assert first["modes"] == [9, 9.5] and first["variance"] == 0.125
    empty = next(item for item in stats if item["class_id"] == 41)
    assert empty["average"] is None and empty["modes"] == []
    demand = all_items(client, MANAGER + "/reports/course-demand", term_id=1)
    sample = next(item for item in demand if item["offering_id"] == 1)
    assert (sample["total_course_requests"], sample["locked_requests"], sample["enrolled_count"]) == (8, 7, 5)
    assert any(item["conversion_percent"] is None for item in demand)
    assert client.get(MANAGER + "/reports/enrollments?term_id=1&status=Dropped").json()["total"] == 1


@pytest.mark.parametrize("db", ["pre_upgrade"], indirect=True)
@pytest.mark.parametrize("complete", [True, False])
def test_upgrade_existing_course_mapping(db, complete):
    cursor = db.cursor()
    migration = (SCRIPTS.parent / "migrations/001_term_windows_course_weights.sql").read_text()
    mapping = "INSERT #CourseWeights VALUES ('ONE',0.4,0.6)" + (",('TWO',0,1)" if complete else "")
    migration = migration.replace("@current_term_id INT = NULL", "@current_term_id INT = 2").replace(
        "-- INSERT #CourseWeights (course_code, progress_weight, final_weight) VALUES (...);", mapping + ";"
    )
    if not complete:
        with pytest.raises(pyodbc.Error, match="51002"):
            cursor.execute(migration)
        # ODBC may already have started another transaction. The rejected batch
        # must roll back the fixture DDL in its enclosing test transaction too.
        assert cursor.execute("SELECT OBJECT_ID('dbo.Courses')").fetchval() is None
        return
    cursor.execute(migration)
    assert cursor.execute("SELECT id FROM dbo.Terms WHERE is_current = 1").fetchval() == 2
    assert cursor.execute("SELECT final_weight FROM dbo.Courses WHERE id = 2").fetchval() == 1
    assert cursor.execute("""
        SELECT COUNT(*) FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Courses')
        AND name IN ('progress_weight','final_weight') AND is_nullable=0 AND default_object_id=0
    """).fetchval() == 2


@pytest.mark.parametrize("command,code", [
    ("UPDATE dbo.Courses SET progress_weight=0.5,final_weight=0.5 WHERE id IN (1,5)", "51101"),
    ("UPDATE dbo.Courses SET progress_weight=0.5,final_weight=0.5 WHERE id=5", "51101"),
    ("UPDATE dbo.CourseOfferings SET term_id=2 WHERE id=1", "51102"),
    ("UPDATE dbo.CourseClasses SET capacity=1 WHERE id IN (1,41)", "51103"),
    ("UPDATE dbo.CourseClasses SET offering_id=2 WHERE id=41", "51103"),
    ("UPDATE dbo.Terms SET is_current=1 WHERE id=2", "UX_Terms_Current"),
    ("UPDATE dbo.Terms SET course_reg_end=NULL WHERE id=1", "CK_Terms_CourseWindow"),
    ("UPDATE dbo.Courses SET progress_weight=0.9 WHERE id=5", "CK_Courses_Weights"),
])
def test_direct_database_guards(db, command, code):
    with pytest.raises(pyodbc.Error, match=code):
        cursor = db.cursor().execute(command)
        while cursor.nextset():
            pass


def test_windows_do_not_mutate_catalog_or_drafts(db):
    client = authorized_client()
    path = MANAGER + "/terms/1"
    assert client.get(path).json()["class_reg_open"] is True
    assert client.patch(MANAGER + "/classes/41", json={"status": "Closed"}).status_code == 200
    past = {"class_reg_start": "2000-01-01T00:00:00Z", "class_reg_end": "2000-01-02T00:00:00Z"}
    term = client.patch(path, json=past).json()
    assert term["is_current"] and not term["class_reg_open"] and term["course_reg_open"]
    assert client.patch(path, json={"is_current": False}).status_code == 200
    assert client.get(MANAGER + "/terms?is_current=true").json()["total"] == 0
    assert client.patch(path, json={"is_current": True}).status_code == 200
    assert client.get(MANAGER + "/classes/41").json()["status"] == "Closed"
    assert db.cursor().execute("SELECT status FROM dbo.StudentClassRequests WHERE id=11").fetchval() == "Selected"
    assert client.patch(path, json={"course_reg_start": "2026-01-01T12:00:00"}).status_code == 422


def test_filters_sort_and_literal_characters(db):
    client = authorized_client()
    result = all_items(client, MANAGER + "/classes")
    expected = db.cursor().execute("""
        SELECT cl.id FROM dbo.CourseClasses cl
        JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
        JOIN dbo.Courses c ON c.id=o.course_id JOIN dbo.Departments d ON d.id=c.department_id
        ORDER BY d.name,cl.class_code,cl.id
    """)
    assert [r["id"] for r in result] == [r[0] for r in expected]
    body = {"course_code": "LAB_A", "title": "Test [100%]", "credit": 1, "department_id": 1,
            "progress_weight": 1, "final_weight": 0}
    assert client.post(MANAGER + "/courses", json=body).status_code == 201
    for literal in ["_", "[", "%", "[100%]"]:
        assert [r["course_code"] for r in client.get(BASE, params={"q":literal}).json()] == ["LAB_A"]
    assert client.get(MANAGER + "/classes", params={"q":"%' OR 1=1 --"}).json()["total"] == 0


def test_deadline_priority_and_schedule(db):
    from app.modules.registration.confirmation.worker import process_deadlines
    from app.modules.registration.course.service import create_course_request, delete_course_request
    from app.modules.registration.exceptions import RegistrationError

    classes = import_module("app.modules.registration.class.service")
    cursor = db.cursor()
    a = create_course_request(45, 1)["id"]
    b = create_course_request(45, 2)["id"]
    other = create_course_request(44, 2)["id"]
    process_deadlines()
    assert cursor.execute("SELECT status FROM dbo.StudentCourseRequests WHERE id=?", a).fetchval() == "Selected"
    with pytest.raises(RegistrationError) as error:
        classes.create_class_request(45, a, 1)
    assert error.value.code == "COURSE_REQUEST_NOT_LOCKED"
    cursor.execute("UPDATE dbo.Terms SET course_reg_end=SYSUTCDATETIME() WHERE id=1")
    with pytest.raises(RegistrationError) as error:
        delete_course_request(45, a)
    assert error.value.code == "REGISTRATION_CLOSED"
    process_deadlines()
    cursor.execute("UPDATE dbo.CourseClasses SET capacity=1 WHERE id=46")
    classes.create_class_request(45, a, 1)
    with pytest.raises(RegistrationError) as error:
        classes.create_class_request(45, b, 45)
    assert error.value.code == "SCHEDULE_CONFLICT"
    winner = classes.create_class_request(45, b, 46)["id"]
    with pytest.raises(RegistrationError) as error:
        classes.replace_class_request(45, winner, 45)
    assert error.value.code == "SCHEDULE_CONFLICT"
    loser = classes.create_class_request(44, other, 46)["id"]
    cursor.execute("UPDATE dbo.Terms SET class_reg_end=SYSUTCDATETIME() WHERE id=1")
    with pytest.raises(RegistrationError) as error:
        classes.delete_class_request(45, winner)
    assert error.value.code == "REGISTRATION_CLOSED"
    process_deadlines()
    process_deadlines()
    assert [tuple(row) for row in cursor.execute("""
        SELECT xr.id,xr.status,xr.class_id,e.status FROM dbo.StudentClassRequests xr
        LEFT JOIN dbo.StudentEnrollments e ON e.class_request_id=xr.id
        WHERE xr.id IN (?,?) ORDER BY xr.id
    """,winner,loser)] == [(winner,"Locked",46,"Verified"),(loser,"Selected",46,None)]


def test_only_one_deadline_coordinator_can_run(db):
    from contextlib import closing
    from app.modules.registration.confirmation.repository import acquire_due_term

    assert acquire_due_term(db.cursor()).id == 1
    with closing(get_connection()) as other:
        other.cursor().execute("SET LOCK_TIMEOUT 2000")
        assert acquire_due_term(other.cursor()) is None
        other.rollback()


@pytest.mark.parametrize("role,expected", [("Lecturer", "GV4302"), ("Manager", "MGR0304")])
def test_staff_code_continues_seed_and_stops_at_limit(db, role, expected, monkeypatch):
    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", Mock())
    client = authorized_client()
    payload = dict(role=role, full_name="Staff", email="new@example.org", password="TestOnly123")
    if role == "Lecturer":
        payload = dict(role=role, full_name="Staff", personal_email="new@example.org", profile={"department_id": 1})
    result = client.post(MANAGER + "/users", json=payload)
    assert result.status_code == 201, result.text
    key = role.lower() + "_code"
    assert result.json()["profile"][key] == expected
    if role == "Lecturer":
        db.cursor().execute("UPDATE dbo.Lecturers SET lecturer_code='GV9999' WHERE id=?", result.json()["id"])
        check_error(client.post(MANAGER + "/users", json=payload), 409, "DUPLICATE_CODE")
        return
    last = {key: expected[:-4] + "9999"}
    assert client.post(MANAGER + "/users", json=dict(payload, email="last@example.org", profile=last)).status_code == 201
    check_error(client.post(MANAGER + "/users", json=dict(payload, email="extra@example.org")), 409, "DUPLICATE_CODE")
    assert not db.cursor().execute("SELECT id FROM dbo.Users WHERE email = ?", "extra@example.org").fetchone()


@pytest.mark.parametrize("resource,name,code", [
    ("courses", "c.title, c.id", "c.course_code, c.id"),
    ("offerings", "c.title, o.id", "c.course_code, o.id"),
    ("classes", "c.title, cl.class_code, cl.id", "cl.class_code, cl.id"),
])
def test_list_sort_before_pagination(db, resource, name, code):
    client = authorized_client()
    source = {
        "courses": "SELECT c.id FROM dbo.Courses c",
        "offerings": "SELECT o.id FROM dbo.CourseOfferings o JOIN dbo.Courses c ON c.id=o.course_id",
        "classes": """SELECT cl.id FROM dbo.CourseClasses cl JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
                      JOIN dbo.Courses c ON c.id=o.course_id""",
    }[resource]
    for sort, order in [("department", "d.name, " + code), ("name", name), ("code", code)]:
        sql = source + " JOIN dbo.Departments d ON d.id=c.department_id ORDER BY " + order
        expected = [row[0] for row in db.cursor().execute(sql)]
        params = {} if sort == "department" else {"sort": sort}
        response = client.get(MANAGER + "/" + resource, params=dict(params, limit=4, offset=3))
        assert response.status_code == 200, response.text
        assert [row["id"] for row in response.json()["items"]] == expected[3:7]
        if resource != "classes":
            path = BASE if resource == "courses" else BASE + "/offerings"
            assert [row["id"] for row in client.get(path, params=params).json()] == expected


def test_account_and_lecturer_sort(db):
    client = authorized_client()
    for sort in ("department", "name", "code"):
        rows = all_items(client, MANAGER + "/users", sort=sort)
        assert len(rows) == len({row["id"] for row in rows}) == 946
        if sort == "department":
            assert rows[-1]["department_id"] is None
        elif sort == "name":
            # Use SQL Server's collation for Vietnamese names.
            expected = db.cursor().execute("SELECT id FROM dbo.Users ORDER BY full_name, id")
            assert [r["id"] for r in rows] == [row[0] for row in expected]
        else:
            assert [r["profile_code"] for r in rows] == sorted(r["profile_code"] for r in rows)
        for root in (BASE, MANAGER + "/courses"):
            response = client.get(root + "/4/lecturers", params={"sort": sort})
            assert response.status_code == 200 and response.json()["total"] >= 2
