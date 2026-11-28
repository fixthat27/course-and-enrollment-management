from unittest.mock import patch
import pytest

from app.core.exceptions import AuthError
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.modules.identity import service
from app.modules.identity.schemas import LoginRequest, UserCreate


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
    with patch("app.modules.identity.repository.get_user_by_email", return_value=fake_user):
        with pytest.raises(AuthError, match="Invalid credentials"):
            service.authenticate_user("test@edu.vn", "WrongPass")


def test_authenticate_user_not_found():
    with patch("app.modules.identity.repository.get_user_by_email", return_value=None):
        with pytest.raises(AuthError, match="Invalid credentials"):
            service.authenticate_user("unknown@edu.vn", "AnyPass")


def test_create_user_duplicate_email():
    existing = {"id": 1, "email": "exists@edu.vn"}
    payload = UserCreate(
        email="exists@edu.vn",
        password="ValidPassword123",
        full_name="User Test",
        role="Student",
        profile={"student_code": "SV001"},
    )
    with patch("app.modules.identity.repository.get_user_by_email", return_value=existing):
        with pytest.raises(service.IdentityError, match="Email already exists"):
            service.create_user(payload)
