
from fastapi import APIRouter, status

from app.db.database import check_database_connection

router = APIRouter()


@router.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    database_healthy = check_database_connection()

    return {
        "status": "healthy" if database_healthy else "unhealthy",
        "database": "connected" if database_healthy else "disconnected",
    }
