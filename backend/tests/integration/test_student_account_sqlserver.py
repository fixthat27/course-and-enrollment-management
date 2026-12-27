"""Verify generated credentials through the Manager and login APIs on SQL Server."""
from unittest.mock import Mock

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
        assert db.cursor().execute("SELECT personal_email FROM dbo.Students WHERE id=?", user_id).fetchval() == recipient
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
    assert db.cursor().execute("SELECT personal_email FROM dbo.Lecturers WHERE id=?", uid).fetchval() == recipient
    assert client.post("/api/v1/auth/login", json={"email": login, "password": password}).status_code == 200
    db.cursor().execute("UPDATE dbo.Departments SET email=NULL WHERE id=1")
    for profile in ({}, {"department_id": 1}, {"department_id": 999999}):
        assert client.post("/api/v1/manager/users", json={**payload, "profile": profile}).status_code == 422
    notify.assert_called_once()
