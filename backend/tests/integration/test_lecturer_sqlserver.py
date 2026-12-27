"""Opt in on the registration fixture after installing the three Khánh scripts."""

from fastapi.testclient import TestClient
import pyodbc
import pytest

from app.main import app
from app.modules.identity.auth.tokens import create_access_token
from app.modules.registration.confirmation.service import lock_class_request
from app.shared.database.transaction import transaction_cursor
from test_registration_sqlserver import offering, pytestmark, race, section, select, state, term  # noqa: F401

BASE = "/api/v1/lecturer"


def client(user):
    return TestClient(app, headers={"Authorization": f"Bearer {create_access_token(user)}"})


def error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code


def test_assignment_roster_grades_and_completion(term):
    parent = offering(term)
    target, empty = section(parent), section(parent)
    request = select(9, term, parent, target)
    api = client(4)
    query = {"is_current": "true", "term_id": term}
    roster = f"{BASE}/classes/{target}/students"
    assert api.get(roster).json()["total"] == 0
    assert api.get(f"{BASE}/classes/{empty}/students").json()["items"] == []
    enrollment = lock_class_request(9, request)["enrollment"]
    url = f"{BASE}/enrollments/{enrollment['id']}"
    grade, complete = url + "/grade", url + "/complete"
    page = api.get(BASE + "/classes", params=query).json()
    assert [(r["id"], r["enrolled_count"]) for r in page["items"]] == [(target, 1), (empty, 0)]
    assert api.get(BASE + "/classes", params={**query, "offset": 2}).json()["total"] == 2
    for q in ["%", "_", "["]:
        assert api.get(BASE + "/classes", params={**query, "q": q}).json()["total"] == 0
    rows = api.get(roster).json()
    assert rows["total"] == 1 and rows["items"][0]["student_id"] == 9
    for user in (1, 5, 9):
        other = client(user)
        error(other.get(roster), 403, "FORBIDDEN")
        error(other.patch(grade, json={"progress_score": 8}), 403, "FORBIDDEN")
        error(other.post(complete), 403, "FORBIDDEN")
    error(api.patch(grade, json={"letter_grade": "A"}), 422, "VALIDATION_ERROR")
    error(api.post(complete, json={}), 422, "VALIDATION_ERROR")
    error(api.post(complete), 409, "GRADE_INCOMPLETE")
    assert api.patch(grade, json={"progress_score": 0, "final_score": 10}).json()["letter_grade"] == "C"
    cleared = api.patch(grade, json={"final_score": None}).json()
    assert cleared["progress_score"] == 0 and cleared["letter_grade"] is None
    error(api.post(complete), 409, "GRADE_INCOMPLETE")
    saved = api.patch(grade, json={"progress_score": 9.49, "final_score": 9.5}).json()
    assert saved["letter_grade"] == "A"  # 9.496, below A+
    result = api.post(complete).json()
    assert result == {**saved, "status": "Completed"}
    assert api.post(complete).json() == result
    error(client(5).post(complete), 403, "FORBIDDEN")
    error(api.patch(grade, json={"final_score": None}), 409, "ENROLLMENT_COMPLETED")


def test_historical_multirow_trigger_and_thresholds(term):
    parent = offering(term)
    target = section(parent)
    ids = [lock_class_request(s, select(s, term, parent, target))["enrollment"]["id"] for s in (9, 10)]
    with transaction_cursor() as cur:
        cur.execute("UPDATE dbo.Terms SET is_current=0 WHERE id=?", term)
        cur.execute("""
            UPDATE dbo.StudentEnrollments
            SET progress_score=CASE WHEN id=? THEN 0 ELSE 10 END, final_score=10
            WHERE id IN (?,?)
        """, ids[0], *ids)
        sql = "SELECT letter_grade FROM dbo.StudentEnrollments WHERE id IN (?,?) ORDER BY id"
        assert [r[0] for r in cur.execute(sql, *ids)] == ["C", "A+"]
        cur.execute("UPDATE dbo.StudentEnrollments SET progress_score=NULL WHERE id IN (?,?)", *ids)
        assert [r[0] for r in cur.execute(sql, *ids)] == [None, None]
        for score, letter in [(0, "F"), (4, "D"), (5, "D+"), (5.5, "C"), (6.5, "C+"),
                              (7, "B"), (8, "B+"), (8.5, "A"), (9.5, "A+"), (10, "A+")]:
            assert cur.execute("SELECT dbo.fn_ScoreToLetterGrade(?)", score).fetchval() == letter
    page = client(4).get(BASE + "/classes", params={"is_current": False, "term_id": term}).json()
    assert page["items"][0]["id"] == target


def confirm(student, request):
    try:
        with transaction_cursor() as cur:
            return cur.execute("""
                DECLARE @id INT;
                EXEC dbo.sp_LockClassRequest ?, ?, @id OUTPUT;
                SELECT @id;
            """, student, request).fetchval()
    except pyodbc.Error as exc:
        if "(51305)" in str(exc):
            return "CLASS_FULL"
        raise


def test_procedure_last_seat_and_repeat(term):
    parent = offering(term)
    target = section(parent, capacity=1)
    a, b = select(9, term, parent, target), select(10, term, parent, target)
    results = race(lambda: confirm(9, a), lambda: confirm(10, b))
    assert results.count("CLASS_FULL") == 1
    for student, request, result in zip((9, 10), (a, b), results):
        if result == "CLASS_FULL":
            assert state(request) == ("Selected", False, 0)
        else:
            assert confirm(student, request) == result
            assert state(request) == ("Locked", True, 1)


def test_deadline_tied_priority_with_grade_trigger(term):
    from app.modules.registration.confirmation.worker import process_deadlines

    parent = offering(term)
    target = section(parent, capacity=1)
    first, second = select(10, term, parent, target), select(9, term, parent, target)
    with transaction_cursor() as cur:
        cur.execute("UPDATE dbo.StudentClassRequests SET selected_at=SYSUTCDATETIME() WHERE id IN (?,?)",
                    first, second)
        cur.execute("UPDATE dbo.Terms SET class_reg_end=SYSUTCDATETIME() WHERE id=?", term)
    process_deadlines()
    process_deadlines()
    assert state(first) == ("Locked", True, 1)
    assert state(second) == ("Selected", False, 0)


def test_procedure_caller_rollback(term):
    parent = offering(term)
    request = select(9, term, parent, section(parent))
    with pytest.raises(RuntimeError, match="rollback probe"):
        with transaction_cursor() as cur:
            cur.execute("BEGIN TRANSACTION")
            assert cur.execute("""
                DECLARE @id INT;
                EXEC dbo.sp_LockClassRequest 9, ?, @id OUTPUT;
                SELECT @id;
            """, request).fetchval()
            raise RuntimeError("rollback probe")
    assert state(request) == ("Selected", False, 0)


def test_insert_trigger_and_dropped_occupancy(term):
    parent = offering(term)
    target = section(parent)
    a, b = [select(student, term, parent, target) for student in (9, 10)]
    with transaction_cursor() as cur:
        cur.execute("""
            UPDATE dbo.StudentClassRequests SET status='Locked', locked_at=SYSUTCDATETIME()
            WHERE id IN (?,?)
        """, a, b)
        cur.execute("""
            INSERT dbo.StudentEnrollments(course_request_id,class_request_id,status,
                                          progress_score,final_score,letter_grade)
            SELECT course_request_id,id,CASE WHEN id=? THEN 'Verified' ELSE 'Dropped' END,
                   10,CASE WHEN id=? THEN 0 END,'A+'
            FROM dbo.StudentClassRequests WHERE id IN (?,?)
        """, a, a, a, b)
        rows = cur.execute("""
            SELECT letter_grade FROM dbo.StudentEnrollments WHERE class_request_id IN (?,?)
            ORDER BY class_request_id
        """, a, b)
        assert [row[0] for row in rows] == ["D", None]
        assert cur.execute("SELECT enrolled_count FROM dbo.vw_ClassOccupancy WHERE class_id=?", target).fetchval() == 2
    rows = client(4).get(f"{BASE}/classes/{target}/students").json()
    assert [row["student_id"] for row in rows["items"]] == [9]


def dropped_enrollment(term, final_score):
    parent = offering(term)
    request = select(9, term, parent, section(parent, lecturer=4))
    enrollment_id = lock_class_request(9, request)["enrollment"]["id"]
    with transaction_cursor() as cur:
        cur.execute("""
            UPDATE dbo.StudentEnrollments
            SET status='Dropped', progress_score=10, final_score=?
            WHERE id=?
        """, final_score, enrollment_id)
    return enrollment_id


def stored_grade(enrollment_id):
    with transaction_cursor() as cur:
        return tuple(cur.execute("""
            SELECT progress_score, final_score, letter_grade, status
            FROM dbo.StudentEnrollments WHERE id=?
        """, enrollment_id).fetchone())


def test_patch_rejects_dropped_enrollment(term):
    enrollment_id = dropped_enrollment(term, None)
    url = f"{BASE}/enrollments/{enrollment_id}/grade"
    before = stored_grade(enrollment_id)
    assert before == (10, None, None, "Dropped")

    error(client(5).patch(url, json={"final_score": 9}), 403, "FORBIDDEN")
    assert stored_grade(enrollment_id) == before
    response = client(4).patch(url, json={"final_score": 9})
    after = stored_grade(enrollment_id)
    error(response, 409, "ENROLLMENT_DROPPED")
    assert after == before


def test_complete_rejects_fully_graded_dropped_enrollment(term):
    enrollment_id = dropped_enrollment(term, 9)
    url = f"{BASE}/enrollments/{enrollment_id}/complete"
    before = stored_grade(enrollment_id)
    assert before == (10, 9, "A", "Dropped")

    error(client(5).post(url), 403, "FORBIDDEN")
    assert stored_grade(enrollment_id) == before
    response = client(4).post(url)
    after = stored_grade(enrollment_id)
    error(response, 409, "ENROLLMENT_DROPPED")
    assert after == before
