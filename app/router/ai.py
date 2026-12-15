import httpx

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app import schemas
from app.oauth2 import get_current_user
from app.schema.ai import TaskSuggestionResponse
from app.service.gentask_suggestion import (
    generate_task_suggestions,
    stream_task_suggestions,
)
from app.service.ollama_service import (
    chat_with_ollama,
    stream_chat_with_ollama,
)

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
        reply = await chat_with_ollama(
    request.message,
    cache_scope=str(current_user.id)
)

        return {
            "reply": reply
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable."
        )


@router.post(
    "/suggest-tasks",
    response_model=TaskSuggestionResponse
)
async def suggest_tasks(prompt: str):

    try:

        result = await generate_task_suggestions(prompt)

        return result

    except Exception as e:

        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable"
        )


@router.post("/suggest-tasks/stream")
async def suggest_tasks_stream(
    request: schemas.AIChatRequest,
    current_user=Depends(get_current_user)
):
    return StreamingResponse(
        stream_task_suggestions(request.message),
        media_type="application/json"
    )




@router.post("/chat/stream")
async def chat_stream(
    request: schemas.AIChatRequest,
    current_user=Depends(get_current_user)
):
    generator = stream_chat_with_ollama(
        request.message,
        cache_scope=str(current_user.id)
    )

    return StreamingResponse(
        generator,
        media_type="text/plain"
    )

