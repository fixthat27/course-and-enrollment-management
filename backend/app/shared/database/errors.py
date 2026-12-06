"""SQL Server constraint classification for pyodbc diagnostics."""


def is_unique_violation(exc: Exception) -> bool:
    diagnostic = str(exc)
    return "(2601)" in diagnostic or "(2627)" in diagnostic


def is_reference_or_check_violation(exc: Exception) -> bool:
    return "(547)" in str(exc)
