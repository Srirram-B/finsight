"""POST /ask — ask FinSight a question (spec 004, Component 12)."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.llm.client import LLMClient, LLMError, get_llm_client
from app.rag.answer import AskResult, answer_question
from app.rag.embeddings import Embedder, get_embedder

router = APIRouter(tags=["ask"])


class AskRequest(BaseModel):
    """What the caller sends. FastAPI rejects anything else with a 422 before our code runs."""

    question: str = Field(min_length=3, max_length=500, examples=["What was the revenue growth?"])
    k: int = Field(default=5, ge=1, le=10, description="how many chunks the LLM reads")


@router.post("/ask", response_model=AskResult)
async def ask(
    request: AskRequest,
    session: AsyncSession = Depends(get_session),
    embedder: Embedder = Depends(get_embedder),
    llm: LLMClient = Depends(get_llm_client),
) -> AskResult:
    try:
        return await answer_question(session, request.question, k=request.k, embedder=embedder, llm=llm)
    except LLMError as exc:
        # The LLM is down or misbehaving: "service unavailable", with the friendly reason.
        raise HTTPException(status_code=503, detail=str(exc)) from exc
