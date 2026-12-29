"""Opt in only on a disposable local CEM_Registration_Test database with scripts 02–10 applied.

Use catalog_fixture.sql in place of 05_data.sql as described in README.md.

The two workers must see committed rows. Each test uses a fresh term and leaves its data
for inspection. No database creation, reset or teardown is performed here.
"""
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
import os
from threading import Barrier
from uuid import uuid4

import pytest

from app.modules.registration.confirmation import repository as confirmation_queries
from app.modules.registration.confirmation.service import lock_class_request, lock_course_requests
from app.modules.registration.course.service import create_course_request
from app.modules.registration.exceptions import RegistrationError
from app.shared.config import DB_NAME, DB_SERVER
from app.shared.database.transaction import transaction_cursor
from app.shared.exceptions import CommandError

classes = import_module("app.modules.registration.class.service")
management = import_module("app.modules.courses.class.service")
pytestmark = pytest.mark.skipif(os.getenv("REGISTRATION_SQL_TESTS") != "1", reason="requires disposable SQL Server")


@pytest.fixture
def term():
    host = DB_SERVER.lower().split(",")[0].split("\\")[0]
    if DB_NAME != "CEM_Registration_Test" or host not in {"localhost", "127.0.0.1", "."}:
        pytest.fail("Use a disposable local CEM_Registration_Test database")
    return new_term()


def new_term():
    with transaction_cursor() as cursor:
        assert cursor.execute("SELECT DB_NAME()").fetchval() == DB_NAME
        cursor.execute("UPDATE dbo.Terms SET is_current=0 WHERE is_current=1")
        return cursor.execute("""
            INSERT INTO dbo.Terms (academic_year, semester, is_current, course_reg_start,course_reg_end,
                                   class_reg_start,class_reg_end) OUTPUT INSERTED.id
            SELECT MAX(academic_year) + 1, 1, 1, DATEADD(day,-1,SYSUTCDATETIME()), DATEADD(day,1,SYSUTCDATETIME()),
                   DATEADD(day,-1,SYSUTCDATETIME()), DATEADD(day,1,SYSUTCDATETIME())
            FROM dbo.Terms WITH (UPDLOCK, HOLDLOCK)
        """).fetchval()


def offering(term, course=1):
    with transaction_cursor() as cursor:
        return cursor.execute("""
            INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
            OUTPUT INSERTED.id VALUES (?, ?, 'Open')
        """, course, term).fetchval()


def section(parent, *, capacity=5, day=2, start="07:00", end="09:00", lecturer=4, status="Open"):
    with transaction_cursor() as cursor:
        return cursor.execute("""
            INSERT INTO dbo.CourseClasses
                (offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
            OUTPUT INSERTED.id VALUES (?, ?, ?, 'R1', ?, ?, ?, ?, ?)
        """, parent, uuid4().hex[:10], lecturer, day, start, end, capacity, status).fetchval()


def select(student, term, parent, target):
    course = create_course_request(student, parent)
    lock_course_requests(student, term)
    return classes.create_class_request(student, course["id"], target)["id"]


def state(request):
    with transaction_cursor() as cursor:
        row = cursor.execute("""
            SELECT xr.status, xr.locked_at, COUNT(e.id)
            FROM dbo.StudentClassRequests xr
            LEFT JOIN dbo.StudentEnrollments e ON e.class_request_id = xr.id
            WHERE xr.id = ? GROUP BY xr.status, xr.locked_at
        """, request).fetchone()
        return row[0], row[1] is not None, row[2]


def race(first, second):
    # Both services open their own transaction and ODBC connection.
    ready = Barrier(2, timeout=10)

    def run(operation):
        ready.wait()
        try:
            return operation()
        except RegistrationError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(run, [first, second]))


def test_lookup_replace_remove_and_rollback(term, monkeypatch):
    parent = offering(term)
    first, second = section(parent), section(parent)
    section(parent, status="Closed")
    page = classes.list_offering_classes(parent, {"role": "Student"}, 1, 1)
    assert page["total"] == 2 and page["items"][0]["id"] == second
    assert page["items"][0]["remaining_seats"] == 5
    assert classes.list_offering_classes(parent, {"role": "Manager"}, 10, 0)["total"] == 3
    assert classes.list_offering_classes(parent, {"role": "Student"}, 1, 2)["items"] == []
    request = select(9, term, parent, first)
    changed = classes.replace_class_request(9, request, second)
    assert changed["class_id"] == second
    classes.delete_class_request(9, request)
    request = classes.create_class_request(9, changed["course_request_id"], first)["id"]

    def fail_insert(*args):
        raise RuntimeError("injected enrollment failure")

    with monkeypatch.context() as patch:
        patch.setattr(confirmation_queries, "insert_enrollment", fail_insert)
        with pytest.raises(RuntimeError, match="injected"):
            lock_class_request(9, request)
    assert state(request) == ("Selected", False, 0)
    lock_class_request(9, request)
    assert state(request) == ("Locked", True, 1)


def test_concurrent_lecturer_assignments_across_offerings(term):
    parents = [offering(term, course) for course in (1, 3)]

    def create(parent):
        try:
            return management.create_managed_class(dict(
                class_code=uuid4().hex[:10], lecturer_id=4, offering_id=parent, day_of_week=1,
                start_time="06:45", end_time="08:15", capacity=30, room="Lab",
            ))
        except CommandError as exc:
            return exc.code

    results = race(lambda: create(parents[0]), lambda: create(parents[1]))
    assert results.count("SCHEDULE_CONFLICT") == 1
    with transaction_cursor() as cursor:
        assert cursor.execute("SELECT COUNT(*) FROM dbo.CourseClasses WHERE offering_id IN (?, ?)",
                              *parents).fetchval() == 1


def test_concurrent_student_codes(term, monkeypatch):
    from app.modules.identity.manage_user.schemas import StudentCreate
    from app.modules.identity.manage_user.service import create_user

    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", lambda *args: None)

    def create():
        account = create_user(StudentCreate(personal_email=f"{uuid4().hex}@example.org",
                                            full_name="Concurrent Student", profile={"admission_year": 2024}))
        return account["profile"]["student_code"]

    first, second = sorted(race(create, create))
    assert first.startswith("SV2024") and second.startswith("SV2024")
    assert len(first) == len(second) == 11 and int(second[-5:]) == int(first[-5:]) + 1


@pytest.mark.parametrize("role,prefix", [("Lecturer", "GV"), ("Manager", "MGR")])
def test_concurrent_staff_codes(term, role, prefix, monkeypatch):
    from app.modules.identity.manage_user.schemas import LecturerCreate, UserCreate
    from app.modules.identity.manage_user.service import create_user

    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", lambda *args: None)

    def create():
        email = f"{uuid4().hex}@example.org"
        if role == "Lecturer":
            payload = LecturerCreate(personal_email=email, full_name="Concurrent Staff", role=role,
                                     profile={"department_id": 1})
        else:
            payload = UserCreate(email=email, password=uuid4().hex, full_name="Concurrent Staff", role=role)
        account = create_user(payload)
        return account["profile"][role.lower() + "_code"]

    first, second = sorted(race(create, create))
    assert all(code.startswith(prefix) and len(code) == len(prefix) + 4 for code in (first, second))
    assert int(second[-4:]) == int(first[-4:]) + 1


def test_last_seat(term):
    parent = offering(term)
    target = section(parent, capacity=1)
    a, b = [select(student, term, parent, target) for student in (9, 10)]
    results = race(lambda: lock_class_request(9, a), lambda: lock_class_request(10, b))
    assert results.count("CLASS_FULL") == 1
    assert sorted([state(a), state(b)]) == [("Locked", True, 1), ("Selected", False, 0)]
    item = classes.list_offering_classes(parent, {"role": "Student"}, 20, 0)["items"][0]
    assert item["enrolled_count"] == 1 and item["remaining_seats"] == 0


def test_dropped_enrollment_keeps_seat_but_does_not_block_schedule(term):
    parent = offering(term)
    target = section(parent, capacity=1)
    waiting = select(10, term, parent, target)
    enrolled = lock_class_request(9, select(9, term, parent, target))
    with transaction_cursor() as cursor:
        cursor.execute("UPDATE dbo.StudentEnrollments SET status = 'Dropped' WHERE id = ?",
                       enrolled["enrollment"]["id"])

    item = classes.list_offering_classes(parent, {"role": "Student"}, 20, 0)["items"][0]
    assert item["enrolled_count"] == 1 and item["remaining_seats"] == 0
    with pytest.raises(RegistrationError) as error:
        lock_class_request(10, waiting)
    assert (error.value.status_code, error.value.code) == (409, "CLASS_FULL")
    assert state(waiting) == ("Selected", False, 0)

    other = offering(term, 2)
    request = select(9, term, other, section(other, lecturer=5))
    lock_class_request(9, request)
    assert state(request) == ("Locked", True, 1)


def test_repeat_lock(term):
    parent = offering(term)
    request = select(9, term, parent, section(parent))
    a, b = race(lambda: lock_class_request(9, request), lambda: lock_class_request(9, request))
    assert a["enrollment"]["id"] == b["enrollment"]["id"]
    assert state(request) == ("Locked", True, 1)


def test_capacity_reduction_competes_with_lock(term):
    parent = offering(term)
    target = section(parent, capacity=2)
    lock_class_request(9, select(9, term, parent, target))
    request = select(10, term, parent, target)

    def reduce_capacity():
        try:
            return management.update_course_class(target, {"capacity": 1})
        except CommandError as exc:
            assert "Capacity cannot be lower" in str(exc)
            return None

    result, reduced = race(lambda: lock_class_request(10, request), reduce_capacity)
    item = classes.list_offering_classes(parent, {"role": "Student"}, 20, 0)["items"][0]
    assert item["capacity"] == item["enrolled_count"]
    if reduced:
        assert result == "CLASS_FULL" and item["capacity"] == 1
    else:
        assert result["class_request"]["status"] == "Locked" and item["capacity"] == 2


@pytest.mark.parametrize("day,start,conflict", [(2, "08:59", True), (2, "09:00", False), (3, "08:00", False)])
def test_simultaneous_schedule_checks(term, day, start, conflict):
    a, b = offering(term), offering(term, 2)
    first, second = section(a), section(b, day=day, start=start, end="11:00", lecturer=5)
    ca, cb = create_course_request(9, a), create_course_request(9, b)
    lock_course_requests(9, term)
    results = race(lambda: classes.create_class_request(9, ca["id"], first),
                   lambda: classes.create_class_request(9, cb["id"], second))
    assert results.count("SCHEDULE_CONFLICT") == int(conflict)
    for item in results:
        if isinstance(item, dict):
            lock_class_request(9, item["id"])
            assert state(item["id"])[2] == 1


def test_concurrent_selection_has_only_one_child(term):
    parent = offering(term)
    first, second = section(parent), section(parent)
    course_id = create_course_request(9, parent)["id"]
    lock_course_requests(9, term)
    results = race(lambda: classes.create_class_request(9, course_id, first),
                   lambda: classes.create_class_request(9, course_id, second))
    assert results.count("CLASS_ALREADY_SELECTED") == 1
    with transaction_cursor() as cursor:
        assert cursor.execute(
            "SELECT COUNT(*) FROM dbo.StudentClassRequests WHERE course_request_id = ?", course_id
        ).fetchval() == 1


def test_switch_racing_confirmation(term):
    parent = offering(term)
    first, second = section(parent), section(parent)
    request = select(9, term, parent, first)
    changed, locked = race(lambda: classes.replace_class_request(9, request, second),
                           lambda: lock_class_request(9, request))
    expected = first if changed == "REQUEST_LOCKED" else second
    assert locked["class_request"]["class_id"] == expected
    assert state(request) == ("Locked", True, 1)


def test_removal_racing_confirmation(term):
    parent = offering(term)
    request = select(9, term, parent, section(parent))
    removed, locked = race(lambda: classes.delete_class_request(9, request),
                           lambda: lock_class_request(9, request))
    if removed == "REQUEST_LOCKED":
        assert locked["class_request"]["id"] == request
        assert state(request) == ("Locked", True, 1)
    else:
        assert removed is None and locked == "RESOURCE_NOT_FOUND"
        with transaction_cursor() as cursor:
            assert cursor.execute(
                "SELECT COUNT(*) FROM dbo.StudentClassRequests WHERE id = ?", request
            ).fetchval() == 0
            assert cursor.execute(
                "SELECT COUNT(*) FROM dbo.StudentEnrollments WHERE class_request_id = ?", request
            ).fetchval() == 0


def test_identical_meeting_times_in_different_terms(term):
    first = offering(term)
    lock_class_request(9, select(9, term, first, section(first)))
    other = new_term()
    second = offering(other)
    request = select(9, other, second, section(second))
    lock_class_request(9, request)
    assert state(request) == ("Locked", True, 1)
