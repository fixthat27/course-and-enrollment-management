from fastapi import FastAPI, HTTPException

from app.api import api_router
from app.shared.database.connection import check_connection

app = FastAPI(
    title="Course Enrollment Management API",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    try:
        check_connection()

        return {
            "status": "ok",
            "database": "connected",
        }

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc


app.include_router(api_router)
