# Operations Guide

## Deployment order

1. Create isolated PostgreSQL and Redis services.
2. Generate unique values for database credentials, `RATE_LIMIT_HASH_KEY` and optional `API_KEY`.
3. Store secrets in the platform secret manager, not in Git or an image.
4. Deploy behind HTTPS with only the application port publicly reachable.
5. Confirm `/health/live` returns 200 and `/health/ready` returns 200.
6. Run one synthetic chat, confirm storage, and inspect logs for metadata only.
7. Configure error-rate, latency, database, Redis and provider-spend alerts.

## Health behavior

- Liveness proves the process can answer HTTP and must not depend on external services.
- Readiness checks model configuration and PostgreSQL connectivity. A 503 removes an unhealthy instance from traffic without forcing a restart loop.

## Scaling

Use Redis when running more than one worker or instance. Run schema migrations during controlled startup and do not edit an already-applied migration; add a new numbered migration. Rate limits identify a request by the server-observed client address plus session ID. Configure the platform's trusted-proxy settings so the application sees the correct client address without trusting arbitrary forwarded headers.

## Backups and recovery

- Enable encrypted automated PostgreSQL backups and test restoration.
- Redis stores temporary rate counters and does not require persistence for this use.
- Back up before migrations and document recovery point/time objectives.
- A lost database removes conversation continuity; it must not expose provider keys.

## Incident response

1. Contain access and preserve relevant metadata logs.
2. Rotate affected provider, database and application credentials.
3. Disable public traffic or set stricter edge limits if abuse is active.
4. Determine whether conversation or audio data was affected.
5. Notify relevant owners/users as legally and contractually required.
6. Fix, test, deploy and document preventive actions.

## Live-provider validation

Offline CI intentionally makes no provider calls. Before launch, verify one controlled Anthropic request, database retention cleanup, Redis limits across two workers, TLS headers, backup restoration and any channel-specific webhook signature.
