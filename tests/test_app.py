import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import main


def test_health_does_not_require_external_services():
    app = main.create_app(None, None, initialize_store=False)
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"ok", "degraded"}
    assert isinstance(payload["database_configured"], bool)
    assert isinstance(payload["model_configured"], bool)


def test_chat_request_rejects_blank_message():
    with pytest.raises(ValidationError):
        main.ChatRequest(
            message="",
            session_id="session-123456789",
        )


def test_chat_request_rejects_whitespace_only_message():
    with pytest.raises(ValidationError):
        main.ChatRequest(
            message="   ",
            session_id="session-123456789",
        )


def test_chat_request_rejects_invalid_session_id():
    with pytest.raises(ValidationError):
        main.ChatRequest(
            message="Hello",
            session_id="invalid session id",
        )


def test_chat_reports_missing_storage_configuration():
    app = main.create_app(None, None, initialize_store=False)
    response = TestClient(app).post(
        "/chat",
        json={
            "message": "Hello",
            "session_id": "session-123456789",
        },
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Conversation storage is not configured"}
