import asyncio
import json
from types import SimpleNamespace

from app import schemas
from app.router import ai as ai_router
from app.service import ollama_service


class MockResponse:
    def __init__(self, lines):
        self.lines = lines

    def raise_for_status(self):
        pass

    async def aiter_lines(self):
        for line in self.lines:
            yield line


class MockResponseContext:
    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self.response

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False


def test_stream_chat_caches_completed_response(monkeypatch):
    class FakeRedis:
        def __init__(self):
            self.value = None
            self.saved = None

        async def get(self, key):
            self.key = key
            return self.value

        async def setex(self, key, ttl, value):
            self.saved = (key, ttl, value)

    fake_redis = FakeRedis()
    monkeypatch.setattr(ollama_service, "redis_client", fake_redis)

    response = MockResponse(
        [
            json.dumps({"message": {"content": "Hello "}}),
            json.dumps(
                {"message": {"content": "there"}, "done": True}
            ),
        ]
    )

    class MockClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return False

        def stream(self, method, url, json):
            return MockResponseContext(response)

    monkeypatch.setattr(ollama_service.httpx, "AsyncClient", MockClient)

    async def collect():
        return [
            chunk
            async for chunk in ollama_service.stream_chat_with_ollama(
                "Hello", cache_scope="user-7"
            )
        ]

    chunks = asyncio.run(collect())

    assert "".join(chunks) == "Hello there"
    assert fake_redis.saved == (fake_redis.key, ollama_service.CACHE_TTL, "Hello there")
    assert fake_redis.key.startswith("ai:chat:")


def test_stream_chat_returns_cached_response_without_calling_ollama(monkeypatch):
    class FakeRedis:
        async def get(self, key):
            self.key = key
            return "Cached reply"

        async def setex(self, key, ttl, value):
            raise AssertionError("Cache hit must not write a new value")

    monkeypatch.setattr(ollama_service, "redis_client", FakeRedis())

    class UnexpectedClient:
        def __init__(self, timeout):
            raise AssertionError("Cache hit must not call Ollama")

    monkeypatch.setattr(
        ollama_service.httpx, "AsyncClient", UnexpectedClient
    )

    async def collect():
        return [
            chunk
            async for chunk in ollama_service.stream_chat_with_ollama(
                "Hello", cache_scope="user-7"
            )
        ]

    assert asyncio.run(collect()) == ["Cached reply"]


def test_chat_stream_uses_authenticated_user_cache_scope(monkeypatch):
    received = {}

    def fake_stream(prompt, cache_scope):
        received["prompt"] = prompt
        received["cache_scope"] = cache_scope

        async def chunks():
            yield "Reply"

        return chunks()

    monkeypatch.setattr(ai_router, "stream_chat_with_ollama", fake_stream)

    response = asyncio.run(
        ai_router.chat_stream(
            schemas.AIChatRequest(message="Hello"),
            current_user=SimpleNamespace(id=23),
        )
    )

    assert response.media_type == "text/plain"
    assert received == {"prompt": "Hello", "cache_scope": "23"}
