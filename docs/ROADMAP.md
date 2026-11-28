# Development Roadmap

This roadmap converts the existing text-chat prototype into a testable Voice AI assistant through small, reviewable changes.

## Milestone 1: project foundation

- [x] Document the current architecture
- [x] State current limitations without production claims
- [x] Define audio-data governance
- [x] Add safe configuration examples
- [x] Review and merge the foundation pull request

## Milestone 2: application safety and testing

- [x] Add a health endpoint that does not require the database or model provider
- [x] Validate missing provider configuration cleanly
- [x] Isolate conversation history by session
- [x] Safely render user and assistant messages
- [x] Add structured error responses
- [x] Add tests for health and request validation
- [x] Add unit tests for message construction
- [x] Add integration tests with fake model and storage adapters

## Milestone 3: consent-gated browser voice

- [x] Require explicit in-page microphone consent
- [x] Add browser speech recognition with text-chat fallback
- [x] Show transcripts for review before sending
- [x] Add optional browser speech synthesis for replies
- [x] Document browser-vendor processing and privacy limits
- [x] Add static tests for consent and safe rendering

## Milestone 4: provider interfaces

- [x] Separate the language-model provider
- [x] Separate the conversation-storage provider
- [x] Add application-factory dependency injection for tests
- [x] Add controlled model and storage failure responses
- [ ] Separate the transport layer
- [x] Add configurable timeouts and retry boundaries
- [x] Record provider, model, latency and outcome without conversation content

## Milestone 5: speech input

- Add a speech-to-text interface
- Support local fixtures and one documented provider
- Reject unsupported formats and oversized files
- Avoid retaining uploaded audio by default
- Test transcription failures and timeouts

## Milestone 6: speech output

- Add a text-to-speech interface
- Support one documented provider and a mock implementation
- Store generated audio only when explicitly configured
- Add voice-selection and language configuration
- Test accessibility and fallback to text

## Milestone 7: consent and evaluation

- Add an explicit consent state before any recording
- Document retention and deletion behavior
- Add a dataset manifest for synthetic or properly licensed evaluation clips
- Add evaluation cases for accuracy, latency, interruptions and unsafe responses
- Publish aggregate test results without exposing personal data

## Milestone 8: deployment hardening

- Add Docker and Compose configuration
- Add authentication, authorization and rate limiting
- Add database migrations
- Add observability and audit events
- Add CI checks for tests, formatting and secret scanning
- Complete a threat model and production-readiness checklist

## Definition of done

A feature is complete only when its code, tests, documentation and data-rights implications have been reviewed. A demonstration is not described as production-ready until security, privacy, reliability and operational requirements have been met.
