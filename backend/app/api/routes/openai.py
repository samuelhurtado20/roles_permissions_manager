from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.openai import PromptRequest, PromptResponse
from app.api.deps import get_openai_service
from app.utils.auth import get_current_user
from app.utils.rbac import require_permission

router = APIRouter(prefix="/openai", tags=["openai"])


@router.post("/generate", response_model=PromptResponse)
async def generate(
    request: PromptRequest,
    service=Depends(get_openai_service),
    current_user: User = Depends(require_permission("chat:create")),
):
    """Send a prompt to OpenAI and return the response. Requires chat:create permission (admin, student)."""
    response = await service.generate(request.prompt)
    return PromptResponse(response=response, model=service.client.api_key and "gpt-4o-mini")
