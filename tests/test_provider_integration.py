from collections import defaultdict

from fastapi.testclient import TestClient

import main
from providers import ChatMessage


class InMemoryConversationStore:
    def __init__(self):
        self.initialized = False
        self.history: dict[str, list[ChatMessage]] = defaultdict(list)

    def initialize(self) -> None:
        self.initialized = True

    def get_recent(self, session_id: str, *, limit: int) -> list[ChatMessage]:
        return self.history[session_id][-limit:]

    def append_exchange(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
    ) -> None:
        self.history[session_id].extend(
            [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_message},
            ]
        )


class RecordingLanguageModel:
    def __init__(self):
        self.calls: list[list[ChatMessage]] = []

    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[ChatMessage],
        max_tokens: int,
    ) -> str:
        assert system_prompt == main.SYSTEM_PROMPT
        assert max_tokens == 500
        self.calls.append(messages)
        return f"Acknowledged: {messages[-1]['content']}"


class FailingLanguageModel:
    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[ChatMessage],
        max_tokens: int,
    ) -> str:
        raise TimeoutError("provider timed out")


class FailingConversationStore(InMemoryConversationStore):
    def get_recent(self, session_id: str, *, limit: int) -> list[ChatMessage]:
        raise ConnectionError("storage unavailable")


def test_chat_works_with_injected_providers_and_isolates_sessions():
    store = InMemoryConversationStore()
    model = RecordingLanguageModel()
    app = main.create_app(store, model)

    with TestClient(app) as client:
        first = client.post(
            "/chat",
            json={"message": "First", "session_id": "session-aaaaaaaa"},
        )
        second = client.post(
            "/chat",
            json={"message": "Second", "session_id": "session-aaaaaaaa"},
        )
        separate = client.post(
            "/chat",
            json={"message": "Separate", "session_id": "session-bbbbbbbb"},
        )

    assert store.initialized is True
    assert first.json() == {"reply": "Acknowledged: First"}
    assert second.json() == {"reply": "Acknowledged: Second"}
    assert separate.json() == {"reply": "Acknowledged: Separate"}
    assert model.calls[1] == [
        {"role": "user", "content": "First"},
        {"role": "assistant", "content": "Acknowledged: First"},
        {"role": "user", "content": "Second"},
    ]
    assert model.calls[2] == [
        {"role": "user", "content": "Separate"},
    ]


def test_language_model_failure_returns_controlled_error(caplog):
    store = InMemoryConversationStore()
    app = main.create_app(store, FailingLanguageModel(), initialize_store=False)

    with caplog.at_level("WARNING"):
        response = TestClient(app).post(
            "/chat",
            json={"message": "Hello", "session_id": "session-aaaaaaaa"},
        )

    assert response.status_code == 502
    assert response.json() == {
        "detail": "The language model is temporarily unavailable"
    }
    assert "provider timed out" not in caplog.text
    assert "error_type=TimeoutError" in caplog.text


def test_storage_failure_returns_controlled_error():
    store = FailingConversationStore()
    app = main.create_app(store, RecordingLanguageModel(), initialize_store=False)

    response = TestClient(app).post(
        "/chat",
        json={"message": "Hello", "session_id": "session-aaaaaaaa"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Conversation storage is unavailable"}


def test_build_messages_does_not_mutate_history():
    history: list[ChatMessage] = [
        {"role": "user", "content": "Earlier"},
        {"role": "assistant", "content": "Previous reply"},
    ]

    messages = main.build_messages(history, "Now")

    assert messages == [
        *history,
        {"role": "user", "content": "Now"},
    ]
    assert len(history) == 2
