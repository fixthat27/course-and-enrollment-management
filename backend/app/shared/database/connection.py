from contextlib import closing

import pyodbc

from app.shared.config import (
    DB_DRIVER,
    DB_NAME,
    DB_PASSWORD,
    DB_SERVER,
    DB_TRUST_SERVER_CERTIFICATE,
    DB_USER,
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


def check_connection():
    """Execute a read-only health probe and close both ODBC resources."""
    with closing(get_connection()) as connection, closing(connection.cursor()) as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
