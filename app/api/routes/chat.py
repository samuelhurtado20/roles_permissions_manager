"""Chat API routes for semantic cache chat feature."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.config import settings
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatHistoryResponse
from app.services.chat import ChatService
from app.utils.auth import get_current_user
from app.utils.rbac import require_role, require_admin

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def submit_question(
    request: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a new question for semantic caching.

    Available to admin and student roles. Reader role receives 403.
    """
    # Only admin and student can create chat conversations
    if user.role is None or user.role.name not in ("admin", "student"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators and students can create chat conversations",
        )

    user_id = user.id

    # Rate limiting per user
    from app.utils.rate_limit import rate_limit
    rate_limit(user_id)

    # Log the request
    from app.utils.logger import get_logger
    logger = get_logger("chat_api")
    logger.info(
        "Chat request received",
        extra={
            "user_id": user_id,
            "question": request.question,
        },
    )

    service = ChatService(db)

    try:
        response = await service.process_chat(user_id, request)
        return response
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Chat processing failed", exc_info=exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI service is temporarily unavailable. Please try again in a few minutes.",
        )


@router.get("/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Get the authenticated user's chat history (paginated).

    Available to all authenticated roles: Administrator, Student (student), Guest, Auditor.
    """
    user_id = user.id

    service = ChatService(db)
    return service.get_history(user_id, limit, offset)


@router.get("/history/{record_id}", response_model=ChatResponse)
def get_chat_record(
    record_id: UUID,
    user: User = Depends(require_role("admin", "student")),
):
    """Get a specific chat record. Admin and student only."""
    service = ChatService(db)
    record = service.get_record(user.id, record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat record not found",
        )
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
async def invalidate_cache_record(
    record_id: UUID,
    user: User = Depends(require_admin),
):
    """Invalidate a cache record (admin-only)."""
    service = ChatService(db)

    if not service.invalidate_record(user.id, record_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat record not found",
        )

    return None
