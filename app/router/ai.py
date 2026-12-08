from fastapi import APIRouter, Depends, HTTPException

from app import schemas
from app.oauth2 import get_current_user
from app.service.ollama_service import chat_with_ollama

router = APIRouter(
    prefix="/ai",
    tags=["AI"]
)


@router.post("/chat", response_model=schemas.AIChatResponse)
async def ai_chat(
    request: schemas.AIChatRequest,
    current_user=Depends(get_current_user)
):

    try:
        reply = await chat_with_ollama(request.message)

        return {
            "reply": reply
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable."
        )