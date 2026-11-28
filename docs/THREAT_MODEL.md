# Threat Model

## Assets

- Provider and infrastructure credentials
- Conversation content and session history
- Service availability and provider spend
- Repository integrity and deployment configuration
- Authorized audio or transcripts, if added later

## Trust boundaries

1. Browser/channel client to FastAPI
2. FastAPI to Redis and PostgreSQL
3. Chat service to the language-model provider
4. CI/build system to the deployment environment
5. Future telephony or messaging provider to its adapter

## Main threats and controls

| Threat | Existing control | Remaining deployment action |
|---|---|---|
| Credential disclosure | Environment-only configuration, `.gitignore`, content-safe logs | Use a secret manager and rotate secrets |
| Prompt/session leakage in logs | Metadata-only logging and regression tests | Restrict log access and retention |
| Abuse and cost exhaustion | Bounded input, timeouts, retries, Redis rate limits | Add budget alerts and edge/WAF limits |
| Session guessing | Cryptographically random browser session ID | Use real user identity for private deployments |
| Cross-site scripting | `textContent`, external assets, strict CSP | Keep CSP strict when adding assets |
| Clickjacking | CSP `frame-ancestors` and `X-Frame-Options` | None unless embedding is deliberately enabled |
| Database outage or slow query | Readiness checks, connect/statement timeouts | Backups, monitoring and capacity planning |
| Rate-limit bypass across workers | Redis-backed shared counters | Protect Redis and test proxy configuration |
| Supply-chain vulnerability | Bounded dependencies, `pip-audit`, minimal image | Review and update dependencies regularly |
| Unauthorized recordings | Explicit browser consent and no audio retention | Obtain written consent for server-side recording |
| Migration tampering | Applied migration checksum verification | Back up before schema changes |

## Explicit limitations

- API-key authentication does not provide per-user roles, password recovery or account lifecycle management.
- Session IDs isolate history but are not proof of identity.
- This repository does not provide an edge firewall, TLS certificates, secret manager, database backups or third-party vendor contracts.
- Browser speech may be processed by the browser vendor outside this application.
- Future Vapi, Retell, Twilio or WhatsApp adapters need webhook signature verification and replay protection specific to that provider.
