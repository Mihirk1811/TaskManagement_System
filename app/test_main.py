import asyncio

from fastapi.responses import Response
from fastapi.testclient import TestClient
from starlette.requests import Request

from . import app
from .middleware.auth_middleware import authentication_middleware
from .oauth2 import create_access_token

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to Task Management API"
    }


def test_openapi_declares_bearer_auth_for_protected_routes():
    openapi = app.openapi()

    assert openapi["components"]["securitySchemes"]["OAuth2PasswordBearer"][
        "type"
    ] == "oauth2"
    assert "security" not in openapi["paths"]["/users/"]["get"]
    assert "security" not in openapi["paths"]["/users/{id}"]["get"]
    assert openapi["paths"]["/task/"]["get"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert openapi["paths"]["/task/{task_id}"]["get"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert openapi["paths"]["/users/"]["post"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert openapi["paths"]["/task/"]["post"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert "security" not in openapi["paths"]["/users/token"]["post"]


def test_public_task_get_uses_supplied_bearer_token():
    token = create_access_token({"user_id": 7})
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/task/4",
            "headers": [
                (b"authorization", f"Bearer {token}".encode()),
            ],
        }
    )

    async def call_next(received_request):
        assert received_request.state.user_id == 7
        return Response()

    response = asyncio.run(
        authentication_middleware(request, call_next)
    )

    assert response.status_code == 200


def test_public_task_get_without_token_remains_public():
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/task/4",
            "headers": [],
        }
    )

    async def call_next(received_request):
        assert not hasattr(received_request.state, "user_id")
        return Response()

    response = asyncio.run(
        authentication_middleware(request, call_next)
    )

    assert response.status_code == 200
