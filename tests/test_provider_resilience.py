from types import SimpleNamespace
from typing import ClassVar

import pytest

import providers


class FakeMessages:
    def __init__(self, *, failure: Exception | None = None):
        self.failure = failure
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.failure:
            raise self.failure
        return SimpleNamespace(
            content=[SimpleNamespace(text="Provider reply")],
        )


class FakeAnthropic:
    instances: ClassVar[list] = []
    failure: ClassVar[Exception | None] = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.messages = FakeMessages(failure=self.failure)
        self.instances.append(self)


def build_model(monkeypatch):
    FakeAnthropic.instances.clear()
    FakeAnthropic.failure = None
    monkeypatch.setattr(providers, "Anthropic", FakeAnthropic)
    return providers.AnthropicLanguageModel(
        api_key="secret-test-key",
        model="test-model",
        timeout_seconds=12.5,
        max_retries=1,
    )


def test_anthropic_client_receives_timeout_and_retry_limits(monkeypatch):
    build_model(monkeypatch)

    assert FakeAnthropic.instances[0].kwargs == {
        "api_key": "secret-test-key",
        "timeout": 12.5,
        "max_retries": 1,
    }


def test_success_metrics_do_not_log_conversation_content(monkeypatch, caplog):
    model = build_model(monkeypatch)

    with caplog.at_level("INFO"):
        reply = model.generate(
            system_prompt="PRIVATE SYSTEM PROMPT",
            messages=[{"role": "user", "content": "PRIVATE USER MESSAGE"}],
            max_tokens=50,
        )

    assert reply == "Provider reply"
    assert "provider=anthropic" in caplog.text
    assert "model=test-model" in caplog.text
    assert "outcome=success" in caplog.text
    assert "PRIVATE" not in caplog.text
    assert "secret-test-key" not in caplog.text


def test_failure_metrics_do_not_log_conversation_content(monkeypatch, caplog):
    model = build_model(monkeypatch)
    FakeAnthropic.instances[0].messages.failure = TimeoutError("PRIVATE FAILURE")

    with caplog.at_level("WARNING"), pytest.raises(TimeoutError):
        model.generate(
            system_prompt="PRIVATE SYSTEM PROMPT",
            messages=[{"role": "user", "content": "PRIVATE USER MESSAGE"}],
            max_tokens=50,
        )

    assert "outcome=error" in caplog.text
    assert "error_type=TimeoutError" in caplog.text
    assert "PRIVATE" not in caplog.text
