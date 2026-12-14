# Security policy

## Reporting
Report vulnerabilities privately via GitHub Security Advisories on this repo.
Do not open public issues for unpatched vulnerabilities. Maintainer-run
reference project — acknowledgement is best-effort within a few days.

## Current security posture (honest summary)
- **Authentication exists (JWT), authorization is still coarse.** Register
  (POST /api/v1/users/, optional password ≥8 chars, PBKDF2-hashed), login at
  POST /api/v1/auth/login (10 req/min/IP), then send the 30-min bearer token
  on all CRUD calls (both services verify the shared `JWT_SECRET`; production
  refuses to start without a ≥32-char secret, managed via Secrets Manager).
  Any authenticated user can currently CRUD everything — there is a `role`
  column but no admin gating yet, and tokens are stateless (no revocation
  list), so treat a leaked token as valid until expiry. Frontend tokens live
  in localStorage (documented XSS-sensitive choice; httpOnly cookies are the
  follow-up). Rate limiting: 120/min/IP global + strict credential-endpoint
  limits (`RATE_LIMIT_ENABLED`).
- Transport: HTTP by default in Terraform; set `certificate_arn` (ACM) to
  enable the HTTPS listener + redirect. RDS is private, encrypted, password
  from `random_password` → Secrets Manager → ECS `secrets` injection.
- Supply chain: Dependabot weekly (pip/npm/docker/terraform/actions), CI gates
  pip-audit (strict), bandit, production `npm audit`, Trivy FS scan, ECR scan-on-push.
- React frontend: no `dangerouslySetInnerHTML`; nginx serves security headers
  (nosniff, frame-deny, referrer-policy). Production npm deps audit clean;
  dev-tooling advisories (vite/vitest) are tracked but not shipped.
- Never commit `.env`/`terraform.tfvars`/state. Rotate anything ever committed.
