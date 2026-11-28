# Development Roadmap

This roadmap records completed repository work and integrations that require external providers.

## Completed foundation

- [x] Document architecture, limitations and data governance
- [x] Isolate conversation history by session
- [x] Add validated requests and controlled error responses
- [x] Add fake-provider integration tests
- [x] Add explicit browser microphone consent
- [x] Show transcripts for review before sending
- [x] Add browser speech synthesis with text fallback
- [x] Separate model and storage provider interfaces
- [x] Add explicit timeouts, bounded retries and privacy-safe metrics

## Completed production hardening

- [x] Separate `ChatService` from the FastAPI transport
- [x] Add optional API-key authentication
- [x] Add in-memory and Redis-backed rate limiting
- [x] Add HMAC protection for rate-limit identities
- [x] Add liveness/readiness endpoints and database health checks
- [x] Add browser security headers and strict CSP-compatible assets
- [x] Add request IDs without logging conversation or session content
- [x] Add versioned, checksum-verified database migrations
- [x] Add configurable data retention cleanup
- [x] Add a non-root, read-only Docker deployment
- [x] Add PostgreSQL and Redis Compose services
- [x] Add CI linting, tests, coverage, compilation and dependency audit
- [x] Add security, threat-model, operations and release documentation

## External-provider extensions

These are intentionally separate because they require an account, credentials, provider-specific contracts and live testing:

- [ ] Add a server-side speech-to-text adapter
- [ ] Add a server-side text-to-speech adapter
- [ ] Add a Vapi, Retell or Twilio phone adapter with webhook verification
- [ ] Add a WhatsApp adapter with provider signature verification
- [ ] Add synthetic or properly licensed audio evaluation fixtures
- [ ] Run deployment load, backup-restore and live-provider tests

## Definition of done

Repository work is complete when code, offline tests, security controls, operations documentation and data-rights implications have been reviewed. A live deployment is complete only after the environment checklist and relevant external-provider checks are verified.
