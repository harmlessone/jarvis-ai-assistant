# Production Readiness Checklist

Repository controls are implemented, but a deployment is ready only after every applicable environment item is verified.

## Required before public traffic

- [ ] HTTPS is enforced at the edge
- [ ] PostgreSQL and Redis are not publicly reachable
- [ ] Secrets are unique, random and stored outside Git
- [ ] `APP_ENV=production`
- [ ] `RATE_LIMIT_HASH_KEY` has at least 32 random characters
- [ ] `API_KEY` is enabled for server-to-server integrations
- [ ] Public browser access has an approved identity or anonymous-use policy
- [ ] Correct trusted-proxy configuration is tested
- [ ] `/health/live` and `/health/ready` are monitored
- [ ] Database backups and restore testing are enabled
- [ ] Message retention matches the privacy policy
- [ ] Error, latency, capacity and provider-cost alerts are enabled
- [ ] A dependency audit and full test suite pass on the deployed commit
- [ ] Logs have access controls and an approved retention period
- [ ] Vendor terms and data-processing locations are reviewed
- [ ] Incident contacts and credential-rotation procedures are documented

## Required for phone or server-side voice

- [ ] Provider webhook signatures and replay protection are implemented
- [ ] Recording consent wording is approved for every operating jurisdiction
- [ ] Recording/transcript retention and deletion are verified
- [ ] Emergency and human-handoff behavior is tested
- [ ] Audio assets have documented ownership and permitted use
- [ ] Load, interruption, silence and timeout scenarios are tested

## Release evidence

Record the commit SHA, test output, dependency-audit result, migration status, deployment date, operator and rollback version for each release.
