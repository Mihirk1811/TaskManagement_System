
from fastapi.testclient import TestClient
from . import app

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
    assert "security" not in openapi["paths"]["/task/"]["get"]
    assert "security" not in openapi["paths"]["/task/{task_id}"]["get"]
    assert openapi["paths"]["/users/"]["post"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert openapi["paths"]["/task/"]["post"]["security"] == [
        {"OAuth2PasswordBearer": []}
    ]
    assert "security" not in openapi["paths"]["/users/token"]["post"]
