from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.main import app
from app.modules.identity.auth import service as auth_service
from app.modules.identity.auth.tokens import create_access_token
from app.modules.identity.manage_user import repository, service
from app.modules.identity.manage_user.schemas import UserCreate, UserFilterQuery, UserUpdate
from app.shared.utils import hash_password

USER = {"id": 1, "email": "manager@example.com", "full_name": "Manager", "role": "Manager", "status": "Active"}

@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client

@pytest.fixture
def account_writer():
    with (
        patch("app.shared.database.transaction.get_connection"),
        patch.object(repository, "get_user_by_email", return_value=None),
        patch.object(repository, "insert_account", return_value=USER["id"]) as account,
        patch.object(repository, "insert_profile") as profile,
        patch.object(repository, "read_account", return_value=USER),
    ):
        yield account, profile


@pytest.mark.parametrize("role,profile", [("Student", {"student_code": "SV1"}), ("Lecturer", {"lecturer_code": "GV1"}), ("Manager", {"manager_code": "QL1"})])
def test_create_role_profile(role, profile, account_writer):
    data = UserCreate(email="test@example.com", password="Password123", full_name="Test", role=role, profile=profile)
    account, profile_insert = account_writer
    with patch.object(service, "notify_student_created") as notify:
        assert service.create_user(data) == USER
    if role == "Student":
        notify.assert_called_once_with(USER["id"], data.email, data.password)
    else:
        notify.assert_not_called()
    cursor, values, hashed = account.call_args.args
    if role == "Student":
        from app.modules.identity.validations import admission_year_now
        profile = {**profile, "admission_year": admission_year_now(), "status": "Undergraduate"}
    profile_insert.assert_called_once_with(cursor, USER["id"], role, profile)
    assert "password" not in values
    assert hashed != data.password


@pytest.mark.parametrize("profile", [{"lecturer_code": "X"}, {"manager_code": "X"}, {"student_code": None}, {"student_code": "  "}])
def test_invalid_student_profile(profile):
    with pytest.raises(ValidationError):
        UserCreate(email="test@example.com", password="Password123", full_name="Test", profile=profile)

@pytest.mark.parametrize("payload", [{}, {"full_name": None}, {"status": None}, {"profile": None}, {"role": "Manager"}])
def test_invalid_patch(payload):
    with pytest.raises(ValidationError):
        UserUpdate(**payload)

def test_null_and_omitted_patch():
    assert UserUpdate(dob=None).model_dump(exclude_unset=True) == {"dob": None}

def test_password_whitespace_preserved():
    payload = UserCreate(email="test@example.com", password="  secret  ", full_name="Test", profile={"student_code": "S1"})
    assert payload.password == "  secret  "

def test_profile_patch_wrong_role():
    with patch.object(repository, "get_user_by_id", return_value=USER):
        with pytest.raises(service.IdentityError) as error:
            service.update_user(1, {"profile": {"student_code": "S1"}})
        assert error.value.status_code == 422

def test_inactive_login():
    with patch.object(repository, "get_user_by_email", return_value={**USER, "status": "Locked", "password_hash": hash_password("Password123")}):
        with pytest.raises(service.IdentityError) as error:
            auth_service.authenticate_user(USER["email"], "Password123")
        assert error.value.code == "ACCOUNT_SUSPENDED"

@pytest.mark.parametrize("path", ["/api/v1/auth/me", "/api/v1/manager/users", "/api/v1/users"])
def test_missing_auth(client, path):
    response = client.get(path)
    assert response.status_code == 401
    assert "error" in response.json()

@pytest.mark.parametrize("role,status,expected", [("Student", "Active", 403), ("Manager", "Locked", 403), ("Manager", "Active", 200)])
def test_access_control(client, role, status, expected):
    with patch.object(repository, "get_user_by_id", return_value={**USER, "role": role, "status": status}), patch.object(repository, "get_all_users", return_value={"items": [], "total": 0, "limit": 20, "offset": 0}):
        response = client.get("/api/v1/manager/users", headers={"Authorization": "Bearer " + create_access_token(1)})
        assert response.status_code == expected

def test_login_and_me_no_hash(client):
    with patch.object(repository, "get_user_by_email", return_value={**USER, "password_hash": hash_password("Password123")}):
        response = client.post("/api/v1/auth/login", json={"email": USER["email"], "password": "Password123"})
        assert response.status_code == 200
        assert "password_hash" not in response.text
        assert response.json()["user"]["id"] == 1

def test_missing_user(client):
    from app.modules.identity.auth.dependencies import get_current_user
    app.dependency_overrides[get_current_user] = lambda: USER
    try:
        with patch.object(repository, "get_user_by_id", return_value=None):
            assert client.get("/api/v1/manager/users/999").status_code == 404
        assert client.get("/api/v1/manager/users?limit=101").status_code == 422
    finally:
        app.dependency_overrides.clear()

def test_repository_pagination_parameters_and_cleanup():
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchone.return_value = (0,)
    cursor.description = [("id",)]
    cursor.fetchall.return_value = []
    with patch.object(repository, "get_connection", return_value=connection):
        result = repository.get_all_users(UserFilterQuery(q="%' OR 1=1 --", department_id=3, offset=40))
    assert result["total"] == 0
    args = cursor.execute.call_args.args
    assert "OR 1=1 --" not in args[0]
    assert args[-2:] == (40, 20)
    cursor.close.assert_called_once()
    connection.close.assert_called_once()

def test_profile_insert_failure_rolls_back():
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchone.return_value = (42,)
    cursor.execute.side_effect = [cursor, RuntimeError("profile failure")]
    payload = UserCreate(email=USER["email"], password="Password123", full_name=USER["full_name"],
                         role="Student", profile={"student_code": "S1"})
    with patch("app.shared.database.transaction.get_connection", return_value=connection), \
            patch.object(repository, "get_user_by_email", return_value=None), \
            patch.object(service, "notify_student_created") as notify:
        with pytest.raises(RuntimeError):
            service.create_user(payload)
    connection.rollback.assert_called_once()
    notify.assert_not_called()
    connection.commit.assert_not_called()
    cursor.close.assert_called_once()
    connection.close.assert_called_once()

def test_openapi_registration():
    schema = app.openapi()
    assert "/api/v1/auth/me" in schema["paths"]
    assert "post" in schema["paths"]["/api/v1/manager/users"]


def test_unsupported_hash_is_controlled():
    from app.modules.identity.exceptions import AuthError
    with patch.object(repository, "get_user_by_email", return_value={**USER, "password_hash": "unsupported"}):
        with pytest.raises(AuthError):
            auth_service.authenticate_user(USER["email"], "Password123")


def test_create_api(client, account_writer):
    from app.modules.identity.auth.dependencies import get_current_user
    app.dependency_overrides[get_current_user] = lambda: USER
    try:
        response = client.post("/api/v1/manager/users", json={"email": "test@example.com", "password": "Password123", "full_name": "Test", "role": "Manager", "profile": {"manager_code": "M1"}})
        assert response.status_code == 201
        assert "password" not in response.text
    finally:
        app.dependency_overrides.clear()
