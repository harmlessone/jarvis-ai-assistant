# Jarvis AI Assistant

A secure, testable foundation for a browser, messaging or telephony AI assistant. The repository includes a consent-aware browser voice interface, a transport-independent chat service, Anthropic and PostgreSQL adapters, shared rate limiting, container deployment and offline CI.

## What is complete

- Transport-independent `ChatService` reusable by web, WhatsApp, Vapi, Retell or Twilio adapters
- FastAPI browser/API transport with validated request models
- Explicit model timeouts and bounded retries
- PostgreSQL conversation history isolated by session
- Versioned, checksum-verified database migrations
- Configurable message retention and startup cleanup
- Optional API-key authentication with constant-time comparison
- Redis-backed rate limits for multi-worker deployment and an in-memory local fallback
- Privacy-safe request/provider metrics that exclude message content, keys and session IDs
- Liveness and readiness endpoints
- Strict content-security, framing, referrer and browser-permission headers
- External browser assets with safe `textContent` rendering
- Explicit microphone consent, transcript review and text fallback
- Non-root, read-only Docker runtime with PostgreSQL and Redis Compose services
- CI linting, security lint rules, test coverage, bytecode checks and dependency auditing

This is a deployment-ready repository foundation, not proof of a live production deployment. Live provider, database, phone and load testing require credentials and infrastructure owned by the deployer.

## Architecture

```mermaid
flowchart TD
    C["Browser or channel adapter"] --> A["FastAPI transport"]
    A --> S["ChatService"]
    S --> L["Language-model adapter"]
    S --> P[("PostgreSQL")]
    A --> R[("Redis rate limits")]
```

The service layer has no FastAPI dependency. New channel adapters can call `ChatService.reply()` without duplicating conversation or provider logic.

## Quick start with Docker

Requirements: Docker and an Anthropic API key.

```bash
cp .env.example .env
# Replace secrets and add POSTGRES_PASSWORD to .env
docker compose up --build
```

Open `http://127.0.0.1:8000`.

## Local Python setup

Requirements: Python 3.12+, PostgreSQL and optionally Redis.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn main:app --reload
```

If `REDIS_URL` is omitted, rate limits are process-local and suitable only for development or a single worker.

## Important configuration

| Variable | Purpose | Default / rule |
|---|---|---|
| `APP_ENV` | Runtime mode | `development`; production disables API docs |
| `ANTHROPIC_API_KEY` | Model credential | Required for ready chat service |
| `DATABASE_URL` | PostgreSQL connection | Required for ready chat service |
| `REDIS_URL` | Shared rate-limit storage | Recommended for multiple workers |
| `API_KEY` | Optional `/chat` authentication | At least 32 characters when set |
| `RATE_LIMIT_HASH_KEY` | HMAC key for rate-limit identities | At least 32 characters in production |
| `RATE_LIMIT_REQUESTS` | Requests per window | `30`, bounded 1–10,000 |
| `RATE_LIMIT_WINDOW_SECONDS` | Rate-limit window | `60`, bounded 1–3,600 |
| `MODEL_TIMEOUT_SECONDS` | Provider timeout | `30`, bounded 1–300 |
| `MODEL_MAX_RETRIES` | Provider retries | `2`, bounded 0–5 |
| `MAX_REQUEST_BYTES` | Maximum HTTP request body | `16384`, bounded 4 KiB–1 MiB |
| `MESSAGE_RETENTION_DAYS` | Stored-message retention | `30`, bounded 1–3,650 |

Never expose a server API key in browser JavaScript. The bundled browser UI is intended for same-origin, rate-limited use when `API_KEY` is unset. Set `API_KEY` for server-to-server/channel adapters or place browser access behind a real identity layer.

## Endpoints

- `GET /` – browser interface
- `POST /chat` – validated chat transport
- `GET /health/live` – process liveness
- `GET /health/ready` – configured dependency readiness
- `GET /health` – compatibility alias for readiness
- `GET /docs` – development/test API docs; disabled in production

## Verification

```bash
python -m pytest -q --cov=. --cov-report=term-missing --cov-fail-under=80
ruff check .
python -m compileall -q config.py main.py providers.py security.py service.py storage.py tests
pip-audit -r requirements.txt -s osv
```

Offline tests use fake adapters and do not call Anthropic, PostgreSQL, Redis or a phone provider.

## Voice and data policy

Browser speech support depends on the browser/vendor. Recognized text is shown for review before submission, and the application does not retain microphone audio. Do not add client recordings, scraped voices or private repositories without explicit authorization.

See [voice privacy](docs/VOICE_PRIVACY.md), [data governance](docs/DATA_GOVERNANCE.md), [security](SECURITY.md), [threat model](docs/THREAT_MODEL.md), [operations](docs/OPERATIONS.md) and the [production checklist](docs/PRODUCTION_CHECKLIST.md).

## Provider integrations

No Vapi account is required to run or test this repository. Vapi, Retell, Twilio, WhatsApp or another channel can be added as a separate adapter when a real account and credentials are available.

## Ownership

Original project maintained by David Adewuyi / Optimus Solution. Third-party packages and any future datasets retain their respective licences.
