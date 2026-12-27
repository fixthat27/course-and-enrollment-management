"""Notify a new student after the account transaction has committed."""
from email.message import EmailMessage
import logging
import os
import smtplib
import ssl

logger = logging.getLogger(__name__)


def notify_student_created(user_id: int, personal_email: str, login_email: str, initial_password: str) -> None:
    """Attempt delivery once. A relay failure must preserve the committed account."""
    try:
        host = os.environ["SMTP_HOST"]
        sender = os.environ["SMTP_FROM"]
        port = int(os.getenv("SMTP_PORT", "587"))
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        if not host or not sender or bool(username) != bool(password):
            raise ValueError("Incomplete SMTP configuration")

        message = EmailMessage()
        message["From"] = sender
        message["To"] = personal_email
        message["Subject"] = "Tài khoản đăng ký học phần của bạn"
        message.set_content(
            f"Tài khoản sinh viên của bạn đã được tạo.\n"
            f"Địa chỉ đăng nhập: {login_email}\n"
            f"Mật khẩu ban đầu: {initial_password}\n"
        )
        with smtplib.SMTP(host, port, timeout=10) as relay:
            relay.starttls(context=ssl.create_default_context())
            if username:
                relay.login(username, password)
            relay.send_message(message)
    except (KeyError, ValueError, OSError, smtplib.SMTPException) as exc:
        logger.error("Student account notification failed for user_id=%s (%s)", user_id, type(exc).__name__)
