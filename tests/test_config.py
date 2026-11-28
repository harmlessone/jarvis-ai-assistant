import pytest

from config import (
    ProviderSettings,
    load_app_settings,
    load_provider_settings,
)


def test_provider_settings_use_safe_defaults():
    assert load_provider_settings({}) == ProviderSettings(
        timeout_seconds=30.0,
        max_retries=2,
    )


def test_provider_settings_accept_bounded_values():
    assert load_provider_settings(
        {
            "MODEL_TIMEOUT_SECONDS": "12.5",
            "MODEL_MAX_RETRIES": "1",
        }
    ) == ProviderSettings(timeout_seconds=12.5, max_retries=1)


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"MODEL_TIMEOUT_SECONDS": "fast"}, "must be a number"),
        ({"MODEL_TIMEOUT_SECONDS": "0"}, "must be between"),
        ({"MODEL_TIMEOUT_SECONDS": "301"}, "must be between"),
        ({"MODEL_MAX_RETRIES": "1.5"}, "must be an integer"),
        ({"MODEL_MAX_RETRIES": "-1"}, "must be between"),
        ({"MODEL_MAX_RETRIES": "6"}, "must be between"),
    ],
)
def test_provider_settings_reject_invalid_values(values, message):
    with pytest.raises(ValueError, match=message):
        load_provider_settings(values)


def test_application_settings_have_bounded_safe_defaults():
    settings = load_app_settings({"APP_ENV": "test"})

    assert settings.history_limit == 20
    assert settings.response_max_tokens == 500
    assert settings.rate_limit_requests == 30
    assert settings.rate_limit_window_seconds == 60
    assert settings.message_retention_days == 30


def test_short_api_key_is_rejected():
    with pytest.raises(ValueError, match="at least 32"):
        load_app_settings({"APP_ENV": "test", "API_KEY": "too-short"})


def test_production_requires_strong_rate_limit_hash_key():
    with pytest.raises(ValueError, match="RATE_LIMIT_HASH_KEY"):
        load_app_settings({"APP_ENV": "production", "RATE_LIMIT_HASH_KEY": "weak"})


@pytest.mark.parametrize(
    "values",
    [
        {"APP_ENV": "invalid"},
        {"APP_ENV": "test", "HISTORY_LIMIT": "0"},
        {"APP_ENV": "test", "RATE_LIMIT_REQUESTS": "0"},
        {"APP_ENV": "test", "MESSAGE_RETENTION_DAYS": "0"},
        {"APP_ENV": "test", "DATABASE_STATEMENT_TIMEOUT_MS": "99"},
    ],
)
def test_application_settings_reject_invalid_bounds(values):
    with pytest.raises(ValueError):
        load_app_settings(values)
