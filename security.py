import hashlib
import hmac
from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic, time
from typing import Protocol

from redis import Redis
from starlette.datastructures import Headers
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


class RateLimiter(Protocol):
    def check(self, identity: str) -> RateLimitDecision: ...


class PayloadTooLargeError(Exception):
    pass


class RequestSizeLimitMiddleware:
    def __init__(self, app: ASGIApp, *, max_bytes: int):
        self._app = app
        self._max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        content_length = Headers(scope=scope).get("content-length")
        if content_length:
            try:
                declared_size = int(content_length)
            except ValueError:
                declared_size = self._max_bytes + 1
            if declared_size > self._max_bytes:
                await self._reject(scope, receive, send)
                return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self._max_bytes:
                    raise PayloadTooLargeError
            return message

        try:
            await self._app(scope, limited_receive, send)
        except PayloadTooLargeError:
            await self._reject(scope, receive, send)

    @staticmethod
    async def _reject(scope: Scope, receive: Receive, send: Send) -> None:
        response = Response(
            content='{"detail":"Request body is too large"}',
            status_code=413,
            media_type="application/json",
        )
        await response(scope, receive, send)


def _digest_identity(identity: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        identity.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


class InMemoryRateLimiter:
    """Thread-safe sliding-window limiter for one application process."""

    def __init__(self, *, limit: int, window_seconds: int, hash_key: str):
        self._limit = limit
        self._window_seconds = window_seconds
        self._hash_key = hash_key
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, identity: str) -> RateLimitDecision:
        key = _digest_identity(identity, self._hash_key)
        now = monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()

            if len(events) >= self._limit:
                retry_after = max(1, int(self._window_seconds - (now - events[0])))
                return RateLimitDecision(False, self._limit, 0, retry_after)

            events.append(now)
            return RateLimitDecision(
                True,
                self._limit,
                self._limit - len(events),
                0,
            )


class RedisRateLimiter:
    """Shared fixed-window limiter for multi-process production deployments."""

    def __init__(
        self,
        *,
        redis_client: Redis,
        limit: int,
        window_seconds: int,
        hash_key: str,
    ):
        self._redis = redis_client
        self._limit = limit
        self._window_seconds = window_seconds
        self._hash_key = hash_key

    def check(self, identity: str) -> RateLimitDecision:
        digest = _digest_identity(identity, self._hash_key)
        window = int(time()) // self._window_seconds
        key = f"jarvis:rate:{window}:{digest}"
        pipeline = self._redis.pipeline()
        pipeline.incr(key)
        pipeline.expire(key, self._window_seconds + 1)
        count, _ = pipeline.execute()
        count = int(count)

        if count > self._limit:
            retry_after = self._window_seconds - (int(time()) % self._window_seconds)
            return RateLimitDecision(False, self._limit, 0, max(1, retry_after))

        return RateLimitDecision(
            True,
            self._limit,
            self._limit - count,
            0,
        )


def build_rate_limiter(
    *,
    redis_url: str | None,
    limit: int,
    window_seconds: int,
    hash_key: str,
) -> RateLimiter:
    if redis_url:
        return RedisRateLimiter(
            redis_client=Redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=3,
                socket_timeout=3,
            ),
            limit=limit,
            window_seconds=window_seconds,
            hash_key=hash_key,
        )

    return InMemoryRateLimiter(
        limit=limit,
        window_seconds=window_seconds,
        hash_key=hash_key,
    )


def valid_api_key(request: Request, expected_api_key: str | None) -> bool:
    if expected_api_key is None:
        return True

    supplied = request.headers.get("x-api-key", "")
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        supplied = authorization[7:].strip()

    return hmac.compare_digest(supplied, expected_api_key)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'none'; form-action 'self'; "
            "frame-ancestors 'none'; img-src 'self' data:; media-src 'self'; "
            "connect-src 'self'; style-src 'self'; script-src 'self'"
        )
        response.headers["Permissions-Policy"] = (
            "microphone=(self), camera=(), geolocation=()"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response
