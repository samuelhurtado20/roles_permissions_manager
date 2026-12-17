"""UBV document models for the RAG ingestion feature.

Tables ``ubv_documents`` / ``ubv_document_chunks`` (migration
``0003_ubv_documents_rag_schema``). The HNSW and GIN indexes and the
partial unique indexes over processed rows are created by the migration
with raw SQL (they are PostgreSQL-specific); the plain indexes declared
here keep autogeneration and SQLite-based unit tests working.
"""

import uuid
from enum import Enum

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from app.db.session import Base


class DocType(str, Enum):
    """Document kind, inferred from filename/content (research Decision 10)."""

    REGLAMENTO = "reglamento"
    RUBRICA = "rubrica"
    TRAMITE = "tramite"
    GUIA_PFG = "guia_pfg"
    TESIS_REFERENCIA = "tesis_referencia"


class NivelEgreso(str, Enum):
    """Graduation level a document applies to."""

    TSU = "TSU"
    LICENCIADO = "Licenciado"
    AMBOS = "Ambos"
    GENERAL = "General"


class DocumentStatus(str, Enum):
    """Persisted ingestion outcomes.

    ``skipped_duplicate`` is batch-summary vocabulary only: duplicates
    never create a new row (the canonical processed row already exists),
    so it is intentionally absent here (research Decision 5).
    """

    PROCESSED = "processed"
    FAILED = "failed"


def _enum_values(enum_class: type[Enum]) -> list[str]:
    return [member.value for member in enum_class]


# JSONB on PostgreSQL, plain JSON elsewhere (SQLite-based unit tests).
JSONVariant = JSON().with_variant(JSONB, "postgresql")


class UbvDocument(Base):
    """Institutional UBV document registered in the RAG corpus."""

    __tablename__ = "ubv_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    # Registered filename: unique among processed rows (partial unique
    # index created by migration 0003; here a plain index for listing).
    filename = Column(String(512), nullable=False, index=True)
    # SHA-256 hex digest of the full file content. Unique among
    # processed rows (partial unique index created by migration 0003).
    content_hash = Column(String(64), nullable=False, index=True)
    doc_type = Column(
        SAEnum(DocType, name="ubv_document_doc_type", values_callable=_enum_values),
        nullable=False,
        default=DocType.TRAMITE,
    )
    nivel_egreso = Column(
        SAEnum(
            NivelEgreso,
            name="ubv_document_nivel_egreso",
            values_callable=_enum_values,
        ),
        nullable=False,
        default=NivelEgreso.GENERAL,
    )
    vigente = Column(Boolean, nullable=False, default=True)
    total_chunks = Column(Integer, nullable=False, default=0)
    status = Column(
        SAEnum(
            DocumentStatus,
            name="ubv_document_status",
            values_callable=_enum_values,
        ),
        nullable=False,
        default=DocumentStatus.PROCESSED,
    )
    error_message = Column(Text, nullable=True)
    processed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)

    chunks = relationship(
        "UbvDocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="UbvDocumentChunk.chunk_index.asc()",
    )
    project = relationship("Project", back_populates="documents")

    __table_args__ = (
        Index("idx_ubv_documents_status_processed_at", "status", "processed_at"),
    )


class UbvDocumentChunk(Base):
    """Ordered, searchable fragment of a UBV document."""

    __tablename__ = "ubv_document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("ubv_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    metadata_json = Column(JSONVariant, nullable=False, default=dict)
    embedding = Column(Vector(1536), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    document = relationship("UbvDocument", back_populates="chunks")

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_ubv_document_chunks_document_index"),
    )