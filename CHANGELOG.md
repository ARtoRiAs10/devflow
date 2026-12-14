# Changelog

## [Unreleased] — production-grade upgrade (branch `production-grade-upgrade`)

### Added (post-audit follow-up)
- **Authentication**: PBKDF2 password hashing, optional password on registration,
  `POST /api/v1/auth/login` (10/min/IP), 30-min JWT bearer tokens required on all
  CRUD endpoints in both services (shared `JWT_SECRET`; production fail-fast
  without ≥32-char secret; Terraform Secrets Manager wiring + ECS injection).
  Frontend Login page, route guard, token-aware API client, 401→logout.
- **Rate limiting**: global 120/min/IP middleware (health-exempt) + slowapi
  decorators on login/register; `RATE_LIMIT_ENABLED` toggle.
- Tests: +15 backend (auth/rate-limit) + 2 frontend (token handling).

### Changed (breaking — read before upgrading)
- **License: Apache-2.0 → GNU GPL-3.0-or-later** (per maintainer instruction).
- Dependencies upgraded to current tested pins (FastAPI 0.109→0.168, SQLAlchemy
  2.0→2.1, Pydantic 2.6→2.14, Starlette via FastAPI) and **split**:
  `requirements.txt` (runtime) vs `requirements-dev.txt` (pytest/ruff/bandit/…).
  `alembic`/`httpx`/`pytest` no longer ship in production images.
- Bare `postgresql://` URLs are normalised to `postgresql+psycopg2://`
  (SQLAlchemy 2.1 selects the psycopg3 driver otherwise) — existing env values keep working.
- CORS default is now an explicit localhost allowlist (was `*`).
- CI/CD workflow moved to repo-root `.github/workflows/ci.yml` (the nested copy
  under `devflow/` never ran). ECR pushes are SHA-tagged only; deploy registers
  new task-definition revisions instead of force-new-deployment on `:latest`.
- `rds_deletion_protection` / `alb_deletion_protection` default to `true`
  (set false in tfvars only for throwaway demo stacks).

### Fixed
- Both backend suites failed at collection without a live Postgres
  (import-time `create_all`, SQLite-incompatible pool args) → lifespan startup,
  SQLite-safe engine factory; suites now pass env-free.
- Frontend Docker build (`npm ci` with no lockfile) → committed lockfile.
- Frontend missing from Compose/CI/Terraform → fully wired (service, ECR, ECS, ALB default).
- ECS health checks used `curl` (absent in slim image) → python3 urllib.
- Pre-existing invalid Terraform HCL (dashboard semicolons, single-line blocks) → `validate` clean.
- `ProductUpdate` negative price/stock bypass; stock read-modify-write race → atomic guarded UPDATE.
- Username/email validators (spaces slipped through; email format unchecked).
- Frontend nginx now env-templated upstreams (Compose names / ECS ALB DNS), unprivileged :8080 image, security headers.

### Added
- 27 backend tests (validation/config/health/BDD per service) + 7 frontend
  Vitest tests; coverage gates (85%); ruff config; pip-audit/bandit/npm-audit CI gates.
- Terraform: frontend ECS service/ECR/log-group, optional HTTPS listener +
  HTTP→HTTPS redirect (`certificate_arn`), frontend outputs.
- Docs: AUDIT.md, BENCHMARKS.md, docs/owasp-checklist.md, docs/deployment.md.

## [1.0.0] — pre-upgrade (`bc04d9e`)
Two FastAPI CRUD services, React frontend (undeployed), Terraform AWS stack,
nested CI workflow. 63 backend + 9 frontend tests (21 pre-upgrade, only runnable with forced SQLite env).
