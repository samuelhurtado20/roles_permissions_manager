"""Document API routes for the UBV RAG ingestion feature.

Thin handlers only: JWT authentication via ``get_current_user``, permission
guards following the authorization matrix from `specs/005-default-user-roles-permissions/contracts/auth-rbac.md`,
and delegation to ``DocumentIngestionService``.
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
from app.utils.rbac import require_permission

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/process", response_model=BatchProcessResponse)
async def process_documents(
    user: User = Depends(require_permission("documents:create")),
    db: Session = Depends(get_db),
):
    """Ingest every new document in the raw dir (documents:create permission: admin only)."""
    if user.project_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario autenticado no tiene un proyecto asignado",
        )

    service = DocumentIngestionService(db=db, project_id=user.project_id)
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
    user: User = Depends(require_permission("documents:read")),
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
):
    """List registered documents (documents:read permission: admin, student, reader), paginated."""
    return DocumentIngestionService().list_documents(limit=limit, offset=offset)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    user: User = Depends(require_permission("documents:delete")),
):
    """Delete a document and all its chunks in cascade (documents:delete permission: admin only)."""

    if not DocumentIngestionService().delete_document(document_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return None
