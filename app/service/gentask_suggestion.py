import httpx
import json

from app.config import settings
from app.schema.ai import TaskSuggestionResponse


TASK_SUGGESTION_SYSTEM_PROMPT = """
You are an AI assistant for a Task Management application.
Generate useful task suggestions matching the provided JSON schema.
Return only valid structured data with no extra prose.
"""


def _build_task_suggestion_payload(prompt: str, stream: bool) -> dict:
    return {
        "model": settings.ollama_model,
        "messages": [
            {
                "role": "system",
                "content": TASK_SUGGESTION_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "format": TaskSuggestionResponse.model_json_schema(),
        "stream": stream,
    }


async def generate_task_suggestions(
    prompt: str
) -> TaskSuggestionResponse:
    url = f"{settings.ollama_base_url}/api/chat"
    payload = _build_task_suggestion_payload(prompt, stream=False)

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(
            120.0,
            connect=10.0
        )
    ) as client:

        response = await client.post(
            url,
            json=payload
        )

        response.raise_for_status()

        result = response.json()

        ai_content = result["message"]["content"]

        parsed_data = json.loads(ai_content)

        validated_data = TaskSuggestionResponse.model_validate(
            parsed_data
        )

        return validated_data


async def stream_task_suggestions(prompt: str):
    url = f"{settings.ollama_base_url}/api/chat"
    payload = _build_task_suggestion_payload(prompt, stream=True)

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(
            120.0,
            connect=10.0
        )
    ) as client:
        async with client.stream(
            "POST",
            url,
            json=payload
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line:
                    continue

                data = json.loads(line)
                content = data.get("message", {}).get("content", "")

                if content:
                    yield content

                if data.get("done"):
                    break
