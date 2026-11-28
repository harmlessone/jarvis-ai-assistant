from collections import defaultdict

import pytest

from service import (
    ChatService,
    ModelUnavailableError,
    ResponsePersistenceError,
    StorageUnavailableError,
)


class Store:
    def __init__(self):
        self.history = defaultdict(list)
        self.fail_read = False
        self.fail_write = False

    def get_recent(self, session_id, *, limit):
        if self.fail_read:
            raise ConnectionError("private database message")
        return self.history[session_id][-limit:]

    def append_exchange(self, session_id, user_message, assistant_message):
        if self.fail_write:
            raise ConnectionError("private database message")
        self.history[session_id].extend(
            [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_message},
            ]
        )


class Model:
    def __init__(self):
        self.calls = []
        self.failure = None

    def generate(self, *, system_prompt, messages, max_tokens):
        if self.failure:
            raise self.failure
        self.calls.append((system_prompt, messages, max_tokens))
        return "Assistant reply"


def build_service(store=None, model=None):
    return ChatService(
        conversation_store=store or Store(),
        language_model=model or Model(),
        system_prompt="System",
        history_limit=2,
        response_max_tokens=123,
    )


def test_service_runs_without_web_server_and_persists_exchange():
    store = Store()
    model = Model()
    service = build_service(store, model)

    reply = service.reply(session_id="session-aaaaaaaa", message="Hello")

    assert reply == "Assistant reply"
    assert store.history["session-aaaaaaaa"][-2:] == [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Assistant reply"},
    ]
    assert model.calls == [
        (
            "System",
            [{"role": "user", "content": "Hello"}],
            123,
        )
    ]


def test_service_maps_storage_read_failure_without_exposing_details(caplog):
    store = Store()
    store.fail_read = True

    with caplog.at_level("WARNING"), pytest.raises(StorageUnavailableError):
        build_service(store=store).reply(
            session_id="session-aaaaaaaa", message="Hello"
        )

    assert "private database message" not in caplog.text
    assert "error_type=ConnectionError" in caplog.text


def test_service_maps_model_failure_without_exposing_details(caplog):
    model = Model()
    model.failure = TimeoutError("private provider message")

    with caplog.at_level("WARNING"), pytest.raises(ModelUnavailableError):
        build_service(model=model).reply(
            session_id="session-aaaaaaaa", message="Hello"
        )

    assert "private provider message" not in caplog.text
    assert "error_type=TimeoutError" in caplog.text


def test_service_maps_persistence_failure():
    store = Store()
    store.fail_write = True

    with pytest.raises(ResponsePersistenceError):
        build_service(store=store).reply(
            session_id="session-aaaaaaaa", message="Hello"
        )
