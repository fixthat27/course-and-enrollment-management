from unittest.mock import patch

from app.modules.identity.mail import notify_account_created


def test_welcome_email(monkeypatch):
    for key, value in {"HOST": "relay.example.org", "FROM": "office@example.org",
                       "USERNAME": "test-user", "PASSWORD": "smtp-test-password"}.items():
        monkeypatch.setenv(f"SMTP_{key}", value)
    with patch("app.modules.identity.mail.smtplib.SMTP") as smtp:
        relay = smtp.return_value.__enter__.return_value
        notify_account_created(12, "personal@example.org", "student@example.org", " example-123 ")
    assert [call[0] for call in relay.method_calls] == ["starttls", "login", "send_message"]
    message = relay.send_message.call_args.args[0]
    assert message["To"] == "personal@example.org"
    assert "Địa chỉ đăng nhập: student@example.org" in message.get_content()
    assert "Mật khẩu ban đầu:  example-123 \n" in message.get_content()
    assert "smtp-test-password" not in message.as_string()


def test_delivery_failure_logs_only_account_identifier(monkeypatch, caplog):
    monkeypatch.setenv("SMTP_HOST", "relay.example.org")
    monkeypatch.setenv("SMTP_FROM", "office@example.org")
    with patch("app.modules.identity.mail.smtplib.SMTP", side_effect=OSError("sensitive diagnostic")):
        notify_account_created(12, "personal@example.org", "student@example.org", "example-123")
    assert "user_id=12" in caplog.text
    assert "student@example.org" not in caplog.text
    assert "sensitive diagnostic" not in caplog.text
    assert "example-123" not in caplog.text
