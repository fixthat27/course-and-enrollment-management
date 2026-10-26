import pyodbc

from app.core.config import (
    DB_SERVER,
    DB_NAME,
    DB_USER,
    DB_PASSWORD,
    DB_DRIVER,
    DB_TRUST_SERVER_CERTIFICATE,
    DB_WINDOWS_AUTH,
)


def get_connection():
    connection_string = (
        f"DRIVER={{{DB_DRIVER}}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"Encrypt=yes;"
        f"TrustServerCertificate={DB_TRUST_SERVER_CERTIFICATE};"
    )

    if DB_WINDOWS_AUTH:
        connection_string += "Trusted_Connection=yes;"
    else:
        connection_string += (
            f"UID={DB_USER};"
            f"PWD={DB_PASSWORD};"
        )

    return pyodbc.connect(connection_string, timeout=5)