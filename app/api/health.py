"""Health check: is the app up, can it reach Postgres, and is pgvector enabled?"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(session: AsyncSession = Depends(get_session)) -> JSONResponse:
    try:
        await session.execute(text("SELECT 1"))
        pgvector_version = await session.scalar(
            text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        )
    except Exception as exc:  # database down or unreachable
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": "unreachable", "detail": type(exc).__name__},
        )

    if pgvector_version is None:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": "ok", "pgvector": "not installed"},
        )

    return JSONResponse(
        content={"status": "ok", "database": "ok", "pgvector": pgvector_version}
    )
