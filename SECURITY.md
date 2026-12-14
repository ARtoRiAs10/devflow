# Security policy

## Reporting
Report vulnerabilities privately via GitHub Security Advisories on this repo.
Do not open public issues for unpatched vulnerabilities. Maintainer-run
reference project — acknowledgement is best-effort within a few days.

## Current security posture (honest summary)
- **No authentication/authorization exists** on the CRUD APIs. Anyone who can
  reach the ALB can list/create/modify users, and user emails are PII.
  Treat deployment as a trusted-network demo until real auth (OIDC/session)
  is added — see `docs/owasp-checklist.md` A01. This is the #1 gap before
  handling real user data.
- Transport: HTTP by default in Terraform; set `certificate_arn` (ACM) to
  enable the HTTPS listener + redirect. RDS is private, encrypted, password
  from `random_password` → Secrets Manager → ECS `secrets` injection.
- Supply chain: Dependabot weekly (pip/npm/docker/terraform/actions), CI gates
  pip-audit (strict), bandit, production `npm audit`, Trivy FS scan, ECR scan-on-push.
- React frontend: no `dangerouslySetInnerHTML`; nginx serves security headers
  (nosniff, frame-deny, referrer-policy). Production npm deps audit clean;
  dev-tooling advisories (vite/vitest) are tracked but not shipped.
- Never commit `.env`/`terraform.tfvars`/state. Rotate anything ever committed.
