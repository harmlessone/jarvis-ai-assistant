from dataclasses import dataclass
from os import environ
from typing import Mapping


@dataclass(frozen=True)
class ProviderSettings:
    timeout_seconds: float
    max_retries: int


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
