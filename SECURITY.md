# Security Policy

## Supported version

Security fixes are applied to the current `main` branch. This private development repository does not promise support for older commits.

## Reporting a vulnerability

Do not open a public issue containing credentials, personal data or exploit details. Contact the repository owner privately with the affected commit, reproduction steps, impact and any suggested remediation. Rotate exposed credentials immediately; deleting a secret from the latest file does not remove it from Git history.

## Implemented controls

- Environment-only secrets and committed `.env` exclusions
- Optional constant-time API-key authentication
- Per-client/session rate limiting with HMAC-hashed identities
- Redis support for consistent multi-worker limits
- Request/model/storage logs without prompts, replies, keys or session IDs
- Strict CSP and browser security headers
- Safe DOM text rendering
- Bounded request fields, provider timeouts, retries and database timeouts
- Separate liveness and dependency readiness checks
- Versioned, checksum-verified schema migrations
- Configurable retention cleanup
- Non-root read-only container runtime
- CI linting, security rules, coverage and dependency audit

## Deployment responsibilities

The deployer must terminate TLS, restrict database and Redis network access, provide unique random secrets, configure backups, monitor errors and capacity, restrict logs, review vendor data-processing terms and complete the production checklist. API keys are suitable for integrations, not end-user identity or fine-grained authorization.

## Data handling

Never submit payment data, passwords, medical records or other sensitive information unless the deployment has a documented legal basis and appropriate controls. Production call recordings and client repositories are not authorized project assets by default.
