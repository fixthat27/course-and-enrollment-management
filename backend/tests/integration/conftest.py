"""Keep SQL Server sessions isolated across integration suites."""
import os

import pyodbc


def pytest_configure():
    # Courses uses USE tempdb. On unixODBC a pooled connection can retain that
    # catalog when registration opens its first connection to the test database.
    # pyodbc requires this setting before the process opens any connection.
    if os.getenv("REGISTRATION_SQL_TESTS") == "1":
        pyodbc.pooling = False
