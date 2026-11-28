# Jarvis AI Assistant

A private development repository for an AI assistant that is being extended from text chat into a consent-aware Voice AI system.

## Current status

This repository currently contains an early working prototype:

- FastAPI backend
- Anthropic Claude response generation
- PostgreSQL conversation storage
- Browser-based chat interface
- Environment-based configuration
- Session-isolated conversation history
- Configuration-aware health reporting
- Safe browser message rendering
- Consent-gated browser speech input and optional spoken replies
- Replaceable language-model and conversation-storage provider interfaces
- Application factory for dependency injection and offline tests
- Explicit model timeouts, bounded retries and content-safe latency metrics

It is **not yet production-ready**. It includes browser-provided speech recognition and synthesis where supported, but it does not yet include server-side speech providers, telephony or an authorized audio dataset.

## Architecture

```mermaid
flowchart LR
    U[Browser user] --> A[FastAPI API]
    A --> L[Claude model]
    A --> D[(PostgreSQL)]
    L --> A
    A --> U
```

## Local setup

### Requirements

- Python 3.11+
- PostgreSQL
- Anthropic API access

### Environment

Copy `.env.example` to `.env` and provide your own values. Never commit credentials.

Provider resilience is configurable with `MODEL_TIMEOUT_SECONDS` (1–300 seconds) and `MODEL_MAX_RETRIES` (0–5). Logs contain provider, model, outcome, duration and error type only; prompts, replies, session IDs and API keys are excluded.

### Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

### Test

```bash
pip install -r requirements-dev.txt
pytest -q
```

The tests do not contact Anthropic or PostgreSQL.

## Voice AI roadmap

The project will be developed in traceable milestones:

1. Document the prototype and its limitations
2. Add tests, safer session handling and input/output protections
3. Add consent-gated browser voice interaction
4. Add speech-to-text and text-to-speech behind provider interfaces
5. Add explicit recording consent and configurable retention
6. Add evaluation fixtures using synthetic or properly licensed audio only
7. Add Docker deployment, observability and production hardening

See [the detailed roadmap](docs/ROADMAP.md).

## Audio-data policy

No client calls, private recordings or scraped voices may be added to this repository. Any future audio asset must have a recorded source, owner, permitted use, licence or consent basis, and retention rule.

See [the data-governance policy](docs/DATA_GOVERNANCE.md) and [voice privacy notes](docs/VOICE_PRIVACY.md).

## Known limitations

- Browser sessions isolate conversation history, but there is no user authentication yet; a session ID is not an identity or authorization boundary.
- API and database calls are synchronous.
- There is no rate limiting, audit log or content-security policy yet.
- The test suite covers health, validation, session isolation, injected-provider integration, controlled failures, bounded settings and privacy-safe metrics.
- Live Anthropic and PostgreSQL contract tests are not included in the offline suite.
- Browser voice support and processing behavior vary by browser and vendor.
- Server-side speech providers and telephony remain roadmap items.

## Development practice

Work is tracked through issues, focused branches and reviewed pull requests. Commit messages describe the actual change. The repository must not be presented as client production work or as containing authorized audio until those claims are demonstrably true.

## Ownership

Original project maintained by David Adewuyi / Optimus Solution. Third-party packages and any future datasets retain their respective licences.
