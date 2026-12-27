import os
import secrets

from dotenv import load_dotenv

load_dotenv()


DB_SERVER = os.getenv("DB_SERVER", "localhost")
DB_NAME = os.getenv("DB_NAME", "CourseEnrollmentManagement")
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_DRIVER = os.getenv(
    "DB_DRIVER",
    "ODBC Driver 18 for SQL Server",
)
DB_TRUST_SERVER_CERTIFICATE = os.getenv(
    "DB_TRUST_SERVER_CERTIFICATE", "yes"
)
DB_WINDOWS_AUTH = (
    os.getenv("DB_WINDOWS_AUTH", "true").lower() == "true"
)

def load_secret_key() -> str:
    key = os.getenv("SECRET_KEY", "")
    if key.strip() in {"", "change-me-in-production", "<change-me-in-production>"}:
        # Local demo only. A shared deployment needs a stable key in the environment.
        return secrets.token_urlsafe(32)
    return key


SECRET_KEY = load_secret_key()
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)
