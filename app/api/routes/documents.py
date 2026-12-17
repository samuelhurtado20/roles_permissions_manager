"""Document API routes for the UBV RAG ingestion feature.

Thin handlers only: JWT authentication via ``get_current_user``, role
guards following the exact pattern of ``DELETE /chat/{record_id}``
(research Decision 11), and delegation to ``DocumentIngestionService``.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.document import BatchProcessResponse, DocumentListResponse
from app.services.documents import (
    BatchInProgressError,
    DocumentIngestionService,
    RawDirUnavailableError,
)
from app.utils.auth import get_current_user
from app.utils.rbac import require_admin, require_role

router = APIRouter(prefix="/documents", tags=["documents"])


def require_admin(user: User) -> None:
    """403 unless the authenticated user has the ADMIN role."""
    if user.role is None or user.role.name != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can perform this operation",
        )


def require_admin_or_read(user: User) -> None:
    """403 unless the authenticated user is ADMIN, student, or READER."""
    if user.role is None or user.role.name not in ("admin", "student", "reader"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators, students, and readers can perform this operation",
        )


@router.post("/process", response_model=BatchProcessResponse)
async def process_documents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ingest every new document in the raw dir (ADMIN only).

    Always returns the batch summary (200) when the raw dir is
    readable; per-file failures are reported inside the summary.
    409 when another batch is already running, 503 when the raw
    directory is missing/unreadable.
    """
    require_admin(user)

    service = DocumentIngestionService(db)
    try:
        return await service.process_batch()
    except BatchInProgressError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya hay un procesamiento de documentos en curso",
        )
    except RawDirUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The documents raw directory is unavailable",
        )


@router.get("/", response_model=DocumentListResponse)
def list_documents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
):
    """List registered documents (ADMIN, student, READER), paginated."""
    require_admin_or_read(user)
    return DocumentIngestionService(db).list_documents(limit=limit, offset=offset)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document and all its chunks in cascade (ADMIN only)."""
    require_admin(user)

    if not DocumentIngestionService(db).delete_document(document_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return None
