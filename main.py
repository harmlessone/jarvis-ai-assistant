import logging
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from config import AppSettings, load_app_settings
from providers import AnthropicLanguageModel, ChatMessage, LanguageModel
from security import (
    RateLimiter,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
    build_rate_limiter,
    valid_api_key,
)
from service import (
    ChatService,
    ModelUnavailableError,
    ResponsePersistenceError,
    StorageUnavailableError,
)
from storage import ConversationStore, PostgresConversationStore

logger = logging.getLogger(__name__)

APP_SETTINGS = load_app_settings()
ROOT_DIR = Path(__file__).parent
INDEX_FILE = ROOT_DIR / "index.html"
STATIC_DIR = ROOT_DIR / "static"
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


class LiveResponse(BaseModel):
    status: str


def build_messages(
    history: list[ChatMessage],
    user_message: str,
) -> list[ChatMessage]:
    return ChatService.build_messages(history, user_message)


def _request_id(request: Request) -> str:
    candidate = request.headers.get("x-request-id", "")
    try:
        return str(UUID(candidate))
    except ValueError:
        return str(uuid4())


def _store_ready(conversation_store: ConversationStore | None) -> bool:
    if conversation_store is None:
        return False
    healthcheck = getattr(conversation_store, "healthcheck", None)
    if healthcheck is None:
        return True
    try:
        return bool(healthcheck())
    except Exception as exc:  # noqa: BLE001 - readiness must fail closed
        logger.warning(
            "conversation_store_health outcome=error error_type=%s",
            type(exc).__name__,
        )
        return False


def create_app(
    conversation_store: ConversationStore | None,
    language_model: LanguageModel | None,
    *,
    settings: AppSettings | None = None,
    rate_limiter: RateLimiter | None = None,
    initialize_store: bool = True,
) -> FastAPI:
    active_settings = settings or APP_SETTINGS
    active_limiter = rate_limiter or build_rate_limiter(
        redis_url=active_settings.redis_url,
        limit=active_settings.rate_limit_requests,
        window_seconds=active_settings.rate_limit_window_seconds,
        hash_key=active_settings.rate_limit_hash_key,
    )
    chat_service = (
        ChatService(
            conversation_store=conversation_store,
            language_model=language_model,
            system_prompt=SYSTEM_PROMPT,
            history_limit=active_settings.history_limit,
            response_max_tokens=active_settings.response_max_tokens,
        )
        if conversation_store is not None and language_model is not None
        else None
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if conversation_store is None:
            logger.warning("conversation_store_initialize outcome=not_configured")
        elif initialize_store:
            try:
                conversation_store.initialize()
                cleanup = getattr(conversation_store, "delete_older_than", None)
                if cleanup is not None:
                    deleted = cleanup(days=active_settings.message_retention_days)
                    logger.info(
                        "conversation_retention outcome=success deleted_count=%s",
                        deleted,
                    )
            except Exception as exc:  # noqa: BLE001 - startup remains observable
                logger.warning(
                    "conversation_store_initialize outcome=error error_type=%s",
                    type(exc).__name__,
                )
        yield

    application = FastAPI(
        title="Jarvis AI Assistant",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if active_settings.environment != "production" else None,
        redoc_url=None,
    )
    application.add_middleware(
        RequestSizeLimitMiddleware,
        max_bytes=active_settings.max_request_bytes,
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = _request_id(request)
        started_at = perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.warning(
                "http_request request_id=%s method=%s path=%s outcome=error "
                "error_type=%s",
                request_id,
                request.method,
                request.url.path,
                type(exc).__name__,
            )
            raise

        duration_ms = round((perf_counter() - started_at) * 1_000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http_request request_id=%s method=%s path=%s status=%s duration_ms=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @application.get("/", include_in_schema=False)
    def home():
        return FileResponse(INDEX_FILE)

    @application.get("/health/live", response_model=LiveResponse)
    def health_live() -> LiveResponse:
        return LiveResponse(status="ok")

    @application.get("/health", response_model=HealthResponse)
    @application.get("/health/ready", response_model=HealthResponse)
    def health_ready(response: Response) -> HealthResponse:
        database_configured = conversation_store is not None
        model_configured = language_model is not None
        ready = _store_ready(conversation_store) and model_configured
        if not ready:
            response.status_code = 503
        return HealthResponse(
            status="ok" if ready else "degraded",
            database_configured=database_configured,
            model_configured=model_configured,
        )

    @application.post("/chat", response_model=ChatResponse)
    def chat(
        request: ChatRequest,
        http_request: Request,
        response: Response,
    ) -> ChatResponse:
        if not valid_api_key(http_request, active_settings.api_key):
            raise HTTPException(
                status_code=401,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if conversation_store is None:
            raise HTTPException(
                status_code=503,
                detail="Conversation storage is not configured",
            )
        if language_model is None or chat_service is None:
            raise HTTPException(
                status_code=503,
                detail="Language model is not configured",
            )

        client_host = http_request.client.host if http_request.client else "unknown"
        try:
            decision = active_limiter.check(f"{client_host}:{request.session_id}")
        except Exception as exc:
            logger.warning(
                "rate_limiter outcome=error error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=503,
                detail="Request protection is temporarily unavailable",
            ) from exc

        response.headers["X-RateLimit-Limit"] = str(decision.limit)
        response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
        if not decision.allowed:
            raise HTTPException(
                status_code=429,
                detail="Too many requests",
                headers={"Retry-After": str(decision.retry_after_seconds)},
            )

        try:
            reply = chat_service.reply(
                session_id=request.session_id,
                message=request.message,
            )
        except StorageUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail="Conversation storage is unavailable",
            ) from exc
        except ModelUnavailableError as exc:
            raise HTTPException(
                status_code=502,
                detail="The language model is temporarily unavailable",
            ) from exc
        except ResponsePersistenceError as exc:
            raise HTTPException(
                status_code=503,
                detail="The response was generated but could not be stored",
            ) from exc

        return ChatResponse(reply=reply)

    return application


default_store: ConversationStore | None = (
    PostgresConversationStore(
        APP_SETTINGS.database_url,
        connect_timeout_seconds=APP_SETTINGS.database_connect_timeout_seconds,
        statement_timeout_ms=APP_SETTINGS.database_statement_timeout_ms,
    )
    if APP_SETTINGS.database_url
    else None
)
default_model: LanguageModel | None = (
    AnthropicLanguageModel(
        api_key=APP_SETTINGS.anthropic_api_key,
        model=APP_SETTINGS.model,
        timeout_seconds=APP_SETTINGS.provider.timeout_seconds,
        max_retries=APP_SETTINGS.provider.max_retries,
    )
    if APP_SETTINGS.anthropic_api_key
    else None
)

app = create_app(default_store, default_model)
