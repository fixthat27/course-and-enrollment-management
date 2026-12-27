"""HTTP contract of the student schedule and history. SQL behavior is covered by the integration suite."""
from datetime import datetime, time
from decimal import Decimal
from unittest.mock import MagicMock, Mock

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository as identity_repository
from app.modules.registration import repository, service
from app.modules.registration.history import repository as history_repository
from app.modules.registration.schedule import repository as schedule_repository

SCHEDULE = "/api/v1/student/schedule"
HISTORY = "/api/v1/student/history"
STUDENT = {"id": 101, "role": "Student", "status": "Active"}
MEETING = {
    "enrollment_id": 701, "class_id": 301, "class_code": "DB01-01", "course_code": "DB01",
    "title": "Database Systems", "room": "R1", "day_of_week": 1, "start_time": time(7),
    "end_time": time(9, 30), "lecturer_name": "Demo Lecturer",
}
RECORD = {
    "enrollment_id": 701, "class_request_id": 601, "term_id": 2, "academic_year": 2025, "semester": 2,
    "course_code": "DB01", "title": "Database Systems", "credit": 3, "class_code": "DB01-01",
    "status": "Completed", "progress_score": Decimal("0.00"), "final_score": None, "letter_grade": None,
    "registered_at": datetime(2025, 2, 4),
}


@pytest.fixture
def page(monkeypatch):
    query = Mock(return_value={"items": [], "total": 0, "limit": 20, "offset": 0})
    monkeypatch.setattr(schedule_repository, "fetch_page", query)
    monkeypatch.setattr(history_repository, "fetch_page", query)
    monkeypatch.setattr(service, "get_connection", MagicMock())
    monkeypatch.setattr(repository, "get_account", lambda *_: STUDENT)
    monkeypatch.setattr(repository, "get_student_profile",
                        lambda *_, **__: {"student_code": "S101", "conflicting_profile": False})
    monkeypatch.setattr(repository, "inconsistent_enrollment_link", lambda *_: None)
    return query


@pytest.fixture
def client(page, monkeypatch):
    monkeypatch.setattr(identity_repository, "get_user_by_id", lambda _: STUDENT)
    with TestClient(app) as client:
        client.headers["Authorization"] = f"Bearer {create_access_token(101)}"
        yield client


def test_schedule_contract(client, page):
    page.return_value = {"items": [{"id": 701, **MEETING}], "total": 1, "limit": 5, "offset": 0}
    response = client.get(SCHEDULE, params={"term_id": 3, "limit": 5})
    assert response.status_code == 200
    assert response.json() == {
        "items": [{**MEETING, "start_time": "07:00:00", "end_time": "09:30:00"}], "total": 1, "limit": 5, "offset": 0,
    }
    assert page.call_args.args[1:] == (5, 0, 101, 3)


def test_history_contract_keeps_zero_null_and_utc(client, page):
    page.return_value = {"items": [{"id": 701, **RECORD}], "total": 1, "limit": 20, "offset": 0}
    item = client.get(HISTORY).json()["items"][0]
    assert item == {**RECORD, "progress_score": 0.0, "registered_at": "2025-02-04T00:00:00Z"}
    assert item["progress_score"] is not None


def test_history_filters_bind_values(client, page):
    params = {"term_id": 2, "term": "2025", "course_code": "A_1", "course_title": "50%",
              "progress_score": "0", "final_score": "8.50", "letter_grade": "A+", "limit": 10, "offset": 5}
    assert client.get(HISTORY, params=params).status_code == 200
    sql, *values = page.call_args.args
    assert values == [10, 5, 101, "%A[_]1%", "%50[%]%", "%2025%", 2, Decimal("0"), Decimal("8.50"), "A+"]
    assert sql.count("?") == len(values) - 2
    assert "is_current = 0" in sql


@pytest.mark.parametrize("url", [
    SCHEDULE, SCHEDULE + "?term_id=0", SCHEDULE + "?term_id=1&student_id=102", SCHEDULE + "?term_id=1&limit=101",
    HISTORY + "?student_id=102", HISTORY + "?progress_score=10.01", HISTORY + "?final_score=-1",
    HISTORY + "?final_score=1.234", HISTORY + "?progress_score=NaN", HISTORY + "?letter_grade=E", HISTORY + "?offset=-1",
])
def test_invalid_queries(client, page, url):
    response = client.get(url)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    page.assert_not_called()


@pytest.mark.parametrize("url", [SCHEDULE + "?term_id=1", HISTORY])
def test_only_active_students_can_read(client, page, monkeypatch, url):
    for change, code in (({"role": "Manager"}, "FORBIDDEN"), ({"role": "Lecturer"}, "FORBIDDEN"),
                         ({"status": "Suspended"}, "ACCOUNT_SUSPENDED")):
        monkeypatch.setattr(identity_repository, "get_user_by_id", lambda _: {**STUDENT, **change})
        response = client.get(url)
        assert (response.status_code, response.json()["error"]["code"]) == (403, code)
    client.headers.pop("Authorization")
    response = client.get(url)
    assert (response.status_code, response.json()["error"]["code"]) == (401, "UNAUTHENTICATED")
    page.assert_not_called()


@pytest.mark.parametrize("url", [SCHEDULE + "?term_id=1", HISTORY])
def test_inconsistent_links_return_no_records(client, page, monkeypatch, url):
    monkeypatch.setattr(repository, "inconsistent_enrollment_link", lambda *_: 501)
    response = client.get(url)
    assert (response.status_code, response.json()["error"]["code"]) == (500, "DATA_INTEGRITY_ERROR")
    assert set(response.json()) == {"error"} and response.json()["error"]["details"] == {}
    page.assert_not_called()


def test_routes_are_in_openapi_with_bearer_auth(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in (SCHEDULE, HISTORY):
        assert paths[path]["get"]["security"] == [{"HTTPBearer": []}]
