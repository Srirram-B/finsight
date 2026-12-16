"""FastAPI entry point. Each feature lives in its own router under app/api/.

Run:  uv run uvicorn app.main:app --reload    then open http://localhost:8000/docs
"""

from fastapi import FastAPI

from app.api.ask import router as ask_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.core.config import get_settings

app = FastAPI(title=get_settings().app_name, description="Ask questions about company annual reports.")
app.include_router(health_router)
app.include_router(documents_router)
app.include_router(ask_router)
