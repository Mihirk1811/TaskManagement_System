import httpx

from app.config import settings


async def chat_with_ollama(prompt: str) -> str:

    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": [
            {
                "role": "system",
                "content": "You are an AI assistant for a Task Management application."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False
    }

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(120.0, connect=10.0)
    ) as client:

        response = await client.post(url, json=payload)

        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]