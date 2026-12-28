"""Verify generated credentials through the Manager and login APIs on SQL Server."""
from unittest.mock import Mock

import pytest

from test_courses_sqlserver import authorized_client, db, pytestmark


def test_generated_student_login(db, monkeypatch):
    notify = Mock()
    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", notify)
    client = authorized_client()
    payload = {"role": "Student", "full_name": "Phùng Đức Thịnh",
               "personal_email": "personal@example.org", "profile": {"admission_year": 2024}}
    logins = []
    for recipient in ("personal@example.org", "other@example.org"):
        payload["personal_email"] = recipient
        response = client.post("/api/v1/manager/users", json=payload)
        assert response.status_code == 201, response.text
        account = response.json()
        student_code = account["profile"]["student_code"]
        login = f"thinhpd.student24{student_code[-5:]}@example.com"
        assert account["email"] == login
        user_id, destination, issued_login, password = notify.call_args.args
        assert (user_id, destination, issued_login) == (account["id"], recipient, login)
        assert password not in response.text
        assert "personal_email" not in account["profile"]
        credentials = {"email": login, "password": password}
        assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
        assert client.post("/api/v1/auth/login", json={**credentials, "email": recipient}).status_code == 401
        logins.append(login)
    assert logins[0] != logins[1]
    for invalid in ({"password": "provided-password"}, {"email": "manual@example.org"},
                    {"profile": {"student_code": "SV00001"}}, {"personal_email": None}):
        assert client.post("/api/v1/manager/users", json={**payload, **invalid}).status_code == 422
    assert notify.call_count == 2


def test_lecturer_uses_department_address(db, monkeypatch):
    notify = Mock()
    monkeypatch.setattr("app.modules.identity.manage_user.service.notify_account_created", notify)
    client = authorized_client()
    payload = {"role": "Lecturer", "full_name": "Phùng Đức Thịnh",
               "personal_email": "teacher@example.org", "profile": {"department_id": 1}}
    response = client.post("/api/v1/manager/users", json=payload)
    assert response.status_code == 201, response.text
    account = response.json()
    number = int(account["profile"]["lecturer_code"][2:])
    expected_login = f"thinhpd.lecturer.soict{number:05d}@example.com"
    assert account["email"] == expected_login
    uid, recipient, login, password = notify.call_args.args
    assert (uid, recipient, login) == (account["id"], payload["personal_email"], expected_login)
    assert "personal_email" not in account["profile"]
    assert client.post("/api/v1/auth/login", json={"email": login, "password": password}).status_code == 200
    db.cursor().execute("UPDATE dbo.Departments SET email=NULL WHERE id=1")
    for profile in ({}, {"department_id": 1}, {"department_id": 999999}):
        assert client.post("/api/v1/manager/users", json={**payload, "profile": profile}).status_code == 422
    notify.assert_called_once()


@pytest.mark.parametrize("user_id,code", [(9, "student_code"), (4, "lecturer_code")])
def test_issued_profile_code_is_read_only(db, user_id, code):
    client = authorized_client()
    path = f"/api/v1/manager/users/{user_id}"
    before = client.get(path).json()
    assert before["profile"][code]

    for route in (path, f"/api/v1/users/{user_id}"):
        for value in ("REPLACEMENT", None, before["profile"][code]):
            response = client.patch(route, json={"full_name": "Changed", "profile": {code: value}})
            assert response.status_code == 422
            assert response.json()["error"]["code"] == "INVALID_INPUT"
    assert client.get(path).json() == before

    response = client.patch(path, json={"full_name": "Changed", "profile": {"department_id": None}})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Changed"
    assert response.json()["profile"]["department_id"] is None
    assert response.json()["profile"][code] == before["profile"][code]


def test_manager_code_remains_editable(db):
    response = authorized_client().patch("/api/v1/manager/users/1", json={"profile": {"manager_code": "MGR9001"}})
    assert response.status_code == 200
    assert response.json()["profile"]["manager_code"] == "MGR9001"
