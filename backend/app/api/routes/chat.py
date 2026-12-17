"""Chat API routes for semantic cache chat feature."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatHistoryResponse
from app.services.chat import ChatService
from app.utils.auth import get_current_user
from app.utils.rbac import require_permission

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def submit_question(
    request: ChatRequest,
    user: User = Depends(require_permission("chat:create")),
):
    """Submit a new question for semantic caching.

    Available to admin and student roles (permission: chat:create). Reader role receives 403.
    """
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

    service = ChatService()

    try:
        response = await service.process_chat(user_id, request, project_id=user.project_id)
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
    user: User = Depends(require_permission("chat:read")),
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Get the authenticated user's chat history (paginated).

    Available to all authenticated roles with chat:read permission: Administrator, Student.
    """
    user_id = user.id

    service = ChatService()

    return service.get_history(user_id, limit, offset)


@router.get("/history/{record_id}", response_model=ChatResponse)
def get_chat_record(
    record_id: UUID,
    user: User = Depends(require_permission("chat:read")),
):
    """Get a specific chat record. Requires chat:read permission (admin, student)."""
    service = ChatService()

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
    user: User = Depends(require_permission("chat:delete")),
):
    """Invalidate a cache record (admin-only)."""
    service = ChatService()

    if not service.invalidate_record(user.id, record_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat record not found",
        )

    return None
