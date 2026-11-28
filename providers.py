from typing import Literal, Protocol, TypedDict

from anthropic import Anthropic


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
    def __init__(self, *, api_key: str, model: str):
        self._client = Anthropic(api_key=api_key)
        self._model = model

    def generate(
        self,
        *,
        system_prompt: str,
        messages: list[ChatMessage],
        max_tokens: int,
    ) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=messages,
        )

        if not response.content:
            raise RuntimeError("The language model returned an empty response")

        first_block = response.content[0]
        text = getattr(first_block, "text", None)
        if not text:
            raise RuntimeError("The language model did not return text content")

        return text
