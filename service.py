import logging

from providers import ChatMessage, LanguageModel
from storage import ConversationStore

logger = logging.getLogger(__name__)


class ChatServiceError(Exception):
    """Base class for transport-independent chat failures."""


class StorageUnavailableError(ChatServiceError):
    pass


class ModelUnavailableError(ChatServiceError):
    pass


class ResponsePersistenceError(ChatServiceError):
    pass


class ChatService:
    def __init__(
        self,
        *,
        conversation_store: ConversationStore,
        language_model: LanguageModel,
        system_prompt: str,
        history_limit: int = 20,
        response_max_tokens: int = 500,
    ):
        self._store = conversation_store
        self._model = language_model
        self._system_prompt = system_prompt
        self._history_limit = history_limit
        self._response_max_tokens = response_max_tokens

    @staticmethod
    def build_messages(
        history: list[ChatMessage], user_message: str
    ) -> list[ChatMessage]:
        return [*history, {"role": "user", "content": user_message}]

    def reply(self, *, session_id: str, message: str) -> str:
        try:
            history = self._store.get_recent(
                session_id,
                limit=self._history_limit,
            )
        except Exception as exc:
            logger.warning(
                "conversation_store_read outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise StorageUnavailableError from exc

        try:
            reply = self._model.generate(
                system_prompt=self._system_prompt,
                messages=self.build_messages(history, message),
                max_tokens=self._response_max_tokens,
            )
        except Exception as exc:
            logger.warning(
                "language_model_request outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise ModelUnavailableError from exc

        try:
            self._store.append_exchange(session_id, message, reply)
        except Exception as exc:
            logger.warning(
                "conversation_store_write outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise ResponsePersistenceError from exc

        return reply
