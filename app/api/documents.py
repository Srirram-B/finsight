"""POST /documents — upload a PDF report and load it into FinSight (spec 004, Component 12; D16)."""

import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.ingest.pdf_parser import IngestError
from app.ingest.service import ingest_pdf
from app.rag.embeddings import Embedder, get_embedder

router = APIRouter(tags=["documents"])


class DocumentLoaded(BaseModel):
    document_id: uuid.UUID
    filename: str
    pages: int
    chunks: int
    seconds: float


@router.post("/documents", response_model=DocumentLoaded)
async def upload_document(
    file: UploadFile = File(description="an annual report PDF"),
    company: str = Form(examples=["TCS"]),
    fiscal_year: str = Form(examples=["FY26"]),
    session: AsyncSession = Depends(get_session),
    embedder: Embedder = Depends(get_embedder),
) -> DocumentLoaded:
    filename = Path(file.filename or "upload.pdf").name  # keep only the name, never a path from the caller
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a .pdf file.")

    # Save the upload to a temporary folder under its own name (re-uploading the same name replaces it, D11).
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / filename
        path.write_bytes(await file.read())
        try:
            report = await ingest_pdf(session, path, company, fiscal_year, embedder=embedder)
        except IngestError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DocumentLoaded(**report.__dict__)
