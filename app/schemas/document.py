"""Pydantic schemas for the UBV document ingestion (RAG) feature."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.document import DocType, DocumentStatus, NivelEgreso


class BatchDetailStatus(str, Enum):
    """Per-file outcome vocabulary of a processing batch."""

    PROCESSED = "processed"
    SKIPPED_DUPLICATE = "skipped_duplicate"
    FAILED = "failed"


class BatchProcessDetail(BaseModel):
    """Outcome of a single file within a processing batch."""

    filename: str
    status: BatchDetailStatus
    chunks_created: int
    moved_to: str | None = None
    error: str | None = None


class BatchProcessResponse(BaseModel):
    """Summary of a whole ``POST /documents/process`` batch.

    Invariant: ``total_found == processed + skipped_duplicate + failed``.
    """

    total_found: int
    processed: int
    skipped_duplicate: int
    failed: int
    details: list[BatchProcessDetail]


class DocumentOut(BaseModel):
    """A registered UBV document as returned by the listing endpoint."""

    id: UUID
    filename: str
    doc_type: DocType
    nivel_egreso: NivelEgreso
    vigente: bool
    total_chunks: int
    status: DocumentStatus
    error_message: str | None = None
    processed_at: datetime

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Paginated document listing (same envelope as chat history)."""

    records: list[DocumentOut]
    total: int
    page: int = Field(ge=1)
    pages: int = Field(ge=1)
