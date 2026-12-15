
import httpx
import json
import hashlib

import redis.asyncio as redis

from redis.exceptions import RedisError

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.config import settings


# Redis connection
redis_client = redis.from_url(
    f"redis://{settings.REDIS_HOST}:"
    f"{settings.REDIS_PORT}/"
    f"{settings.REDIS_DB}",
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=3,
)

CACHE_TTL = 3600  # 1 hour

SYSTEM_PROMPT = (
    "You are an AI assistant for a Task Management application."
)


def _chat_cache_key(prompt: str, cache_scope: str) -> str:
    cache_data = (
        f"{settings.ollama_model}:"
        f"{SYSTEM_PROMPT}:"
        f"{cache_scope}:"
        f"{prompt.strip()}"
    )
    cache_hash = hashlib.sha256(cache_data.encode("utf-8")).hexdigest()
    return f"ai:chat:{cache_hash}"


# Actual Ollama API call
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type(httpx.HTTPError),
)
async def generate_response(prompt: str) -> str:

    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "stream": False,
    }

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(120.0, connect=10.0)
    ) as client:

        response = await client.post(url, json=payload)
        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]


# Redis caching + Ollama
async def chat_with_ollama(
    prompt: str,
    cache_scope: str = "",
) -> str:
    cache_key = _chat_cache_key(prompt, cache_scope)

    # 1. Check Redis
    try:
        cached_response = await redis_client.get(cache_key)

        if cached_response is not None:
            print("AI CACHE HIT")
            return cached_response

    except RedisError as error:
        print(f"Redis read error: {error}")

    # 2. Cache MISS: Call Ollama
    print("AI CACHE MISS")

    ai_response = await generate_response(prompt)

    # 3. Save answer in Redis
    try:
        await redis_client.setex(
            cache_key,
            CACHE_TTL,
            ai_response,
        )

        print("AI response saved in Redis")

    except RedisError as error:
        print(f"Redis write error: {error}")

    # 4. Return answer
    return ai_response


# Streaming endpoint service

async def stream_chat_with_ollama(
    prompt: str,
    cache_scope: str = ""
):
    cache_data = (
        f"{settings.ollama_model}:"
        f"{SYSTEM_PROMPT}:"
        f"{cache_scope}:"
        f"{prompt.strip()}"
    )

    cache_hash = hashlib.sha256(
        cache_data.encode("utf-8")
    ).hexdigest()

    cache_key = f"ai:chat:{cache_hash}"

    # 1. Check Redis cache
    try:
        cached_response = await redis_client.get(cache_key)

        if cached_response is not None:
            print("AI STREAM CACHE HIT")
            yield cached_response
            return

    except RedisError as error:
        print(f"Redis read error: {error}")

    print("AI STREAM CACHE MISS")

    # 2. Call Ollama
    url = f"{settings.ollama_base_url}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": True,
    }

    full_response = []

    timeout = httpx.Timeout(120.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST", url, json=payload
        ) as response:

            response.raise_for_status()

            async for line in response.aiter_lines():

                if not line:
                    continue

                data = json.loads(line)

                content = data.get(
                    "message", {}
                ).get("content", "")

                if content:
                    full_response.append(content)
                    yield content

                if data.get("done"):
                    break

    # 3. Save completed response in Redis
    final_response = "".join(full_response)

    if final_response:
        try:
            await redis_client.setex(
                cache_key,
                CACHE_TTL,
                final_response
            )
            print("AI STREAM RESPONSE SAVED IN REDIS")

        except RedisError as error:
            print(f"Redis write error: {error}")
