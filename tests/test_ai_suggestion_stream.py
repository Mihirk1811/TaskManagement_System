import asyncio
import json

from app.schema.ai import TaskSuggestionResponse
from app.service import gentask_suggestion


def test_stream_task_suggestions_uses_schema_and_returns_json_chunks(
    monkeypatch,
):
    request_payload = {}
    response_lines = [
        json.dumps({"message": {"content": '{"tasks":['}}),
        json.dumps(
            {
                "message": {
                    "content": (
                        '{"title":"Plan","description":"Create a plan",'
                        '"priority":"high"}]}'
                    )
                },
                "done": True,
            }
        ),
    ]

    class MockResponse:
        def raise_for_status(self):
            pass

        async def aiter_lines(self):
            for line in response_lines:
                yield line

    class MockResponseContext:
        async def __aenter__(self):
            return MockResponse()

        async def __aexit__(self, exc_type, exc_value, traceback):
            return False

    class MockClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return False

        def stream(self, method, url, json):
            request_payload.update(json)
            return MockResponseContext()

    monkeypatch.setattr(gentask_suggestion.httpx, "AsyncClient", MockClient)

    async def collect_chunks():
        return [
            chunk
            async for chunk in gentask_suggestion.stream_task_suggestions(
                "Suggest one task"
            )
        ]

    chunks = asyncio.run(collect_chunks())
    response = TaskSuggestionResponse.model_validate_json("".join(chunks))

    assert request_payload["format"] == TaskSuggestionResponse.model_json_schema()
    assert request_payload["stream"] is True
    assert response.tasks[0].title == "Plan"
    assert response.tasks[0].priority == "high"
