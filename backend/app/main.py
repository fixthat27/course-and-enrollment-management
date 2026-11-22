from fastapi import FastAPI, HTTPException
from app.api import api_router
from app.database.connection import get_connection

app = FastAPI(
    title="Course Enrollment Management API",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    try:
        connection = get_connection()

        try:
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
        finally:
            connection.close()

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
