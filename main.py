from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from config import load_provider_settings
from providers import AnthropicLanguageModel, ChatMessage, LanguageModel
from storage import ConversationStore, PostgresConversationStore


logger = logging.getLogger(__name__)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
DATABASE_URL = os.getenv("DATABASE_URL")
PROVIDER_SETTINGS = load_provider_settings()
INDEX_FILE = Path(__file__).with_name("index.html")
SYSTEM_PROMPT = (
    "You are Jarvis, David's personal AI assistant. "
    "Be concise, useful, organized, and proactive. "
    "Use information from this session when relevant."
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4_000)
    session_id: str = Field(
        min_length=16,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
    )

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must contain non-whitespace characters")
        return value


class ChatResponse(BaseModel):
    reply: str


class HealthResponse(BaseModel):
    status: str
    database_configured: bool
    model_configured: bool


def build_messages(
    history: list[ChatMessage],
    user_message: str,
) -> list[ChatMessage]:
    return [*history, {"role": "user", "content": user_message}]


def create_app(
    conversation_store: ConversationStore | None,
    language_model: LanguageModel | None,
    *,
    initialize_store: bool = True,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if conversation_store is None:
            logger.warning("Conversation storage is not configured; chat is unavailable")
        elif initialize_store:
            try:
                conversation_store.initialize()
            except Exception as exc:
                logger.warning(
                    "conversation_store_initialize outcome=error error_type=%s",
                    type(exc).__name__,
                )

        yield

    application = FastAPI(
        title="Jarvis AI Assistant",
        version="0.3.0",
        lifespan=lifespan,
    )

    @application.get("/")
    def home():
        return FileResponse(INDEX_FILE)

    @application.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        database_configured = conversation_store is not None
        model_configured = language_model is not None
        status = "ok" if database_configured and model_configured else "degraded"
        return HealthResponse(
            status=status,
            database_configured=database_configured,
            model_configured=model_configured,
        )

    @application.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        if conversation_store is None:
            raise HTTPException(
                status_code=503,
                detail="Conversation storage is not configured",
            )

        if language_model is None:
            raise HTTPException(
                status_code=503,
                detail="Language model is not configured",
            )

        try:
            history = conversation_store.get_recent(request.session_id, limit=20)
        except Exception as exc:
            logger.warning(
                "conversation_store_read outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=503,
                detail="Conversation storage is unavailable",
            ) from exc

        messages = build_messages(history, request.message)

        try:
            reply = language_model.generate(
                system_prompt=SYSTEM_PROMPT,
                messages=messages,
                max_tokens=500,
            )
        except Exception as exc:
            logger.warning(
                "language_model_request outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=502,
                detail="The language model is temporarily unavailable",
            ) from exc

        try:
            conversation_store.append_exchange(
                request.session_id,
                request.message,
                reply,
            )
        except Exception as exc:
            logger.warning(
                "conversation_store_write outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=503,
                detail="The response was generated but could not be stored",
            ) from exc

        return ChatResponse(reply=reply)

    return application


default_store: ConversationStore | None = (
    PostgresConversationStore(DATABASE_URL) if DATABASE_URL else None
)
default_model: LanguageModel | None = (
    AnthropicLanguageModel(
        api_key=ANTHROPIC_API_KEY,
        model=CLAUDE_MODEL,
        timeout_seconds=PROVIDER_SETTINGS.timeout_seconds,
        max_retries=PROVIDER_SETTINGS.max_retries,
    )
    if ANTHROPIC_API_KEY
    else None
)

app = create_app(default_store, default_model)
