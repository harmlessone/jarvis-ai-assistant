from collections.abc import Mapping
from dataclasses import dataclass
from os import environ


@dataclass(frozen=True)
class ProviderSettings:
    timeout_seconds: float
    max_retries: int


@dataclass(frozen=True)
class AppSettings:
    environment: str
    anthropic_api_key: str | None
    model: str
    database_url: str | None
    redis_url: str | None
    api_key: str | None
    provider: ProviderSettings
    history_limit: int
    response_max_tokens: int
    max_request_bytes: int
    rate_limit_requests: int
    rate_limit_window_seconds: int
    rate_limit_hash_key: str
    message_retention_days: int
    database_connect_timeout_seconds: int
    database_statement_timeout_ms: int


def _read_float(
    values: Mapping[str, str],
    name: str,
    *,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw_value = values.get(name)
    if raw_value is None:
        return default

    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc

    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")

    return value


def _read_int(
    values: Mapping[str, str],
    name: str,
    *,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    raw_value = values.get(name)
    if raw_value is None:
        return default

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc

    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")

    return value


def _optional(values: Mapping[str, str], name: str) -> str | None:
    value = values.get(name, "").strip()
    return value or None


def load_provider_settings(
    values: Mapping[str, str] | None = None,
) -> ProviderSettings:
    source = environ if values is None else values
    return ProviderSettings(
        timeout_seconds=_read_float(
            source,
            "MODEL_TIMEOUT_SECONDS",
            default=30.0,
            minimum=1.0,
            maximum=300.0,
        ),
        max_retries=_read_int(
            source,
            "MODEL_MAX_RETRIES",
            default=2,
            minimum=0,
            maximum=5,
        ),
    )


def load_app_settings(values: Mapping[str, str] | None = None) -> AppSettings:
    source = environ if values is None else values
    environment = source.get("APP_ENV", "development").strip().lower()
    if environment not in {"development", "test", "production"}:
        raise ValueError("APP_ENV must be development, test, or production")

    api_key = _optional(source, "API_KEY")
    hash_key = source.get("RATE_LIMIT_HASH_KEY", "local-development-only")

    if api_key is not None and len(api_key) < 32:
        raise ValueError("API_KEY must contain at least 32 characters")
    if environment == "production" and len(hash_key) < 32:
        raise ValueError(
            "RATE_LIMIT_HASH_KEY must contain at least 32 characters in production"
        )

    return AppSettings(
        environment=environment,
        anthropic_api_key=_optional(source, "ANTHROPIC_API_KEY"),
        model=source.get("CLAUDE_MODEL", "claude-haiku-4-5-20251001"),
        database_url=_optional(source, "DATABASE_URL"),
        redis_url=_optional(source, "REDIS_URL"),
        api_key=api_key,
        provider=load_provider_settings(source),
        history_limit=_read_int(
            source, "HISTORY_LIMIT", default=20, minimum=1, maximum=100
        ),
        response_max_tokens=_read_int(
            source, "RESPONSE_MAX_TOKENS", default=500, minimum=50, maximum=4_096
        ),
        max_request_bytes=_read_int(
            source,
            "MAX_REQUEST_BYTES",
            default=16_384,
            minimum=4_096,
            maximum=1_048_576,
        ),
        rate_limit_requests=_read_int(
            source, "RATE_LIMIT_REQUESTS", default=30, minimum=1, maximum=10_000
        ),
        rate_limit_window_seconds=_read_int(
            source,
            "RATE_LIMIT_WINDOW_SECONDS",
            default=60,
            minimum=1,
            maximum=3_600,
        ),
        rate_limit_hash_key=hash_key,
        message_retention_days=_read_int(
            source, "MESSAGE_RETENTION_DAYS", default=30, minimum=1, maximum=3_650
        ),
        database_connect_timeout_seconds=_read_int(
            source,
            "DATABASE_CONNECT_TIMEOUT_SECONDS",
            default=5,
            minimum=1,
            maximum=60,
        ),
        database_statement_timeout_ms=_read_int(
            source,
            "DATABASE_STATEMENT_TIMEOUT_MS",
            default=5_000,
            minimum=100,
            maximum=60_000,
        ),
    )
