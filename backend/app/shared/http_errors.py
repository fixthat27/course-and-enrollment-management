from fastapi.responses import JSONResponse


def error_response(status_code, code, message, details=None, headers=None):
    """Render an application error with a bearer challenge for 401 responses."""
    if status_code == 401 and headers is None:
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={"error": {"code": code, "message": message, "details": details or {}}},
    )
