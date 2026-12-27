from datetime import timedelta
from unittest.mock import patch

import pytest
from jose import JWTError, jwt

from app.modules.identity.auth import service as auth_service
from app.modules.identity.auth.tokens import create_access_token, decode_access_token
from app.modules.identity.exceptions import AuthError
from app.modules.identity.manage_user import repository, service
from app.modules.identity.manage_user.schemas import UserCreate
from app.shared import config
from app.shared.utils import hash_password, verify_password


@pytest.mark.parametrize("value", [None, "", "  ", "change-me-in-production", "<change-me-in-production>"])
def test_missing_or_example_key_is_random(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("SECRET_KEY", raising=False)
    else:
        monkeypatch.setenv("SECRET_KEY", value)
    assert config.load_secret_key() != config.load_secret_key()


def test_configured_key_is_preserved(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-only-configured-key")
    assert config.load_secret_key() == "test-only-configured-key"


def test_token_requires_expiration():
    token = jwt.encode({"sub": "42"}, config.SECRET_KEY, algorithm=config.ALGORITHM)
    with pytest.raises(JWTError):
        decode_access_token(token)


def test_expired_token_is_rejected():
    with pytest.raises(JWTError):
        decode_access_token(create_access_token(42, timedelta(minutes=-1)))


def test_login_email_is_bound_as_a_parameter():
    email = "o'connor@example.com"
    with patch.object(repository, "get_connection") as connect:
        cursor = connect.return_value.cursor.return_value
        repository.get_user_by_email(email)
        sql, parameter = cursor.execute.call_args.args
        assert "u.email = ?" in sql
        assert email not in sql
        assert parameter == email


def test_password_hashing():
    raw = "MySecret123!"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_creation_and_decode():
    token = create_access_token(subject=42)
    assert isinstance(token, str)
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert "exp" in payload


def test_authenticate_user_invalid_password():
    fake_user = {
        "id": 1,
        "email": "test@edu.vn",
        "password_hash": hash_password("CorrectPass"),
        "status": "Active",
    }
    with patch("app.modules.identity.manage_user.repository.get_user_by_email", return_value=fake_user):
        with pytest.raises(AuthError, match="Invalid credentials"):
            auth_service.authenticate_user("test@edu.vn", "WrongPass")


def test_authenticate_user_not_found():
    with patch("app.modules.identity.manage_user.repository.get_user_by_email", return_value=None):
        with pytest.raises(AuthError, match="Invalid credentials"):
            auth_service.authenticate_user("unknown@edu.vn", "AnyPass")


def test_create_user_duplicate_email():
    existing = {"id": 1, "email": "exists@edu.vn"}
    payload = UserCreate(
        email="exists@edu.vn",
        password="ValidPassword123",
        full_name="User Test",
        role="Student",
        profile={"student_code": "SV001"},
    )
    with patch("app.modules.identity.manage_user.repository.get_user_by_email", return_value=existing):
        with pytest.raises(service.IdentityError, match="Email already exists"):
            service.create_user(payload)
