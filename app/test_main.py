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
    assert openapi["paths"]["/users/"]["get"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert openapi["paths"]["/users/{id}"]["get"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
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


def test_password_recovery_routes_are_public():
    for path in ("/users/forgot-password", "/users/reset-password"):
        request = Request(
            {
                "type": "http",
                "method": "POST",
                "path": path,
                "headers": [],
            }
        )

        async def call_next(received_request):
            return Response()

        response = asyncio.run(
            authentication_middleware(request, call_next)
        )
        assert response.status_code == 200


def test_unauthorized_response_keeps_frontend_cors_headers():
    response = client.get(
        "/users/me",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )


def test_vite_loopback_origins_can_call_the_api():
    for origin in (
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ):
        response = client.options(
            "/task/",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin


def test_unconfigured_remote_origin_is_not_allowed():
    response = client.options(
        "/task/",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
