"""Health check endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.db.session import get_db
from app.schemas.common import SuccessResponse

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse,
    summary="Health check",
    description="Check if the API is running"
)
async def health_check():
    """Check API health."""
    return SuccessResponse(message="API is healthy")


@router.get(
    "/db",
    response_model=SuccessResponse,
    summary="Database health check",
    description="Check if the database connection is working"
)
async def db_health_check(db: AsyncSession = Depends(get_db)):
    """Check database health."""
    try:
        await db.execute(text("SELECT 1"))
        return SuccessResponse(message="Database is healthy")
    except Exception as e:
        return SuccessResponse(message=f"Database error: {str(e)}")
