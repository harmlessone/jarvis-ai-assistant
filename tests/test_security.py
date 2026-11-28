from starlette.requests import Request

from security import InMemoryRateLimiter, valid_api_key


def make_request(headers=None):
    raw_headers = [
        (key.lower().encode("latin-1"), value.encode("latin-1"))
        for key, value in (headers or {}).items()
    ]
    return Request({"type": "http", "headers": raw_headers})


def test_in_memory_limiter_blocks_after_limit():
    limiter = InMemoryRateLimiter(limit=2, window_seconds=60, hash_key="secret")

    assert limiter.check("identity").allowed is True
    assert limiter.check("identity").allowed is True
    blocked = limiter.check("identity")

    assert blocked.allowed is False
    assert blocked.remaining == 0
    assert blocked.retry_after_seconds >= 1


def test_rate_limit_identities_are_isolated():
    limiter = InMemoryRateLimiter(limit=1, window_seconds=60, hash_key="secret")

    assert limiter.check("first").allowed is True
    assert limiter.check("second").allowed is True


def test_api_key_accepts_bearer_or_explicit_header():
    expected = "a" * 32

    assert valid_api_key(
        make_request({"Authorization": f"Bearer {expected}"}), expected
    )
    assert valid_api_key(make_request({"X-API-Key": expected}), expected)
    assert not valid_api_key(make_request({"X-API-Key": "wrong"}), expected)


def test_api_key_is_optional_when_not_configured():
    assert valid_api_key(make_request(), None)
