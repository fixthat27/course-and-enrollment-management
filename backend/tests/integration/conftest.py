"""Keep SQL Server sessions isolated across integration suites."""
import os

import pyodbc


def pytest_configure():
    # Independent workers must start with fresh SQL Server sessions.
    # pyodbc requires this setting before the process opens any connection.
    if os.getenv("REGISTRATION_SQL_TESTS") == "1":
        pyodbc.pooling = False
