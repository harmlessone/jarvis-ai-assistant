import logging
from time import perf_counter
from typing import Literal, Protocol, TypedDict

from anthropic import Anthropic


logger = logging.getLogger(__name__)


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class LanguageModel(Protocol):
    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[ChatMessage],
        max_tokens: int,
    ) -> str: ...


class AnthropicLanguageModel:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_retries: int,
    ):
        self._client = Anthropic(
            api_key=api_key,
            timeout=timeout_seconds,
            max_retries=max_retries,
        )
        self._model = model

    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[ChatMessage],
        max_tokens: int,
    ) -> str:
        started_at = perf_counter()
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=messages,
            )
        except Exception as exc:
            duration_ms = round((perf_counter() - started_at) * 1_000, 2)
            logger.warning(
                "language_model_request provider=anthropic model=%s "
                "outcome=error duration_ms=%s error_type=%s",
                self._model,
                duration_ms,
                type(exc).__name__,
            )
            raise

        duration_ms = round((perf_counter() - started_at) * 1_000, 2)
        logger.info(
            "language_model_request provider=anthropic model=%s "
            "outcome=success duration_ms=%s",
            self._model,
            duration_ms,
        )

        if not response.content:
            raise RuntimeError("The language model returned an empty response")

        first_block = response.content[0]
        text = getattr(first_block, "text", None)
        if not text:
            raise RuntimeError("The language model did not return text content")

        return text
