import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import main
from config import load_app_settings
from security import InMemoryRateLimiter

TEST_SETTINGS = load_app_settings(
    {
        "APP_ENV": "test",
        "RATE_LIMIT_HASH_KEY": "test-only-rate-limit-key",
    }
)


def test_liveness_does_not_require_external_services():
    app = main.create_app(None, None, settings=TEST_SETTINGS, initialize_store=False)
    response = TestClient(app).get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_missing_dependencies():
    app = main.create_app(None, None, settings=TEST_SETTINGS, initialize_store=False)
    response = TestClient(app).get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded",
        "database_configured": False,
        "model_configured": False,
    }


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
    app = main.create_app(
        None, None, settings=TEST_SETTINGS, initialize_store=False
    )
    response = TestClient(app).post(
        "/chat",
        json={
            "message": "Hello",
            "session_id": "session-123456789",
        },
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Conversation storage is not configured"}


def test_security_headers_and_request_id_are_added():
    app = main.create_app(None, None, settings=TEST_SETTINGS, initialize_store=False)
    response = TestClient(app).get("/health/live")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["x-request-id"]


def test_provided_request_id_must_be_a_uuid():
    app = main.create_app(None, None, settings=TEST_SETTINGS, initialize_store=False)
    response = TestClient(app).get(
        "/health/live", headers={"X-Request-ID": "not-a-valid-id"}
    )

    assert response.headers["x-request-id"] != "not-a-valid-id"


def test_chat_requires_configured_api_key():
    settings = load_app_settings(
        {
            "APP_ENV": "test",
            "API_KEY": "a" * 32,
            "RATE_LIMIT_HASH_KEY": "test-only-rate-limit-key",
        }
    )
    app = main.create_app(None, None, settings=settings, initialize_store=False)

    response = TestClient(app).post(
        "/chat",
        json={"message": "Hello", "session_id": "session-123456789"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_rate_limit_returns_retry_after():
    class Store:
        def get_recent(self, session_id, *, limit):
            return []

        def append_exchange(self, session_id, user_message, assistant_message):
            return None

    class Model:
        def generate(self, *, system_prompt, messages, max_tokens):
            return "OK"

    limiter = InMemoryRateLimiter(
        limit=1,
        window_seconds=60,
        hash_key="test-only-rate-limit-key",
    )
    app = main.create_app(
        Store(),
        Model(),
        settings=TEST_SETTINGS,
        rate_limiter=limiter,
        initialize_store=False,
    )
    client = TestClient(app)
    payload = {"message": "Hello", "session_id": "session-123456789"}

    first = client.post("/chat", json=payload)
    second = client.post("/chat", json=payload)

    assert first.status_code == 200
    assert first.headers["x-ratelimit-remaining"] == "0"
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1


def test_oversized_request_is_rejected_before_json_parsing():
    app = main.create_app(None, None, settings=TEST_SETTINGS, initialize_store=False)

    response = TestClient(app).post(
        "/chat",
        content="x" * (TEST_SETTINGS.max_request_bytes + 1),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 413
    assert response.json() == {"detail": "Request body is too large"}
    assert response.headers["x-content-type-options"] == "nosniff"
