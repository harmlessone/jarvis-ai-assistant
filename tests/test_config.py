import pytest

from config import ProviderSettings, load_provider_settings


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
