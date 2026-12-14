# Audit — DevFlow (production-grade upgrade, 2026-12-14)

## Detection (SKILL.md Phase 0)

**Primary: Web app full-stack (Module A) + Backend API (Module B).**
Evidence: React/Vite SPA (`devflow/frontend/`), two FastAPI CRUD microservices
(user-service :8000, product-service :8001), nginx API proxying, Pydantic schemas.

**Also: Infrastructure/DevOps (Module I).** Evidence: full Terraform AWS stack
(`devflow/terraform/`: VPC, ALB, ECS Fargate, ECR, RDS PostgreSQL, Secrets
Manager, CloudWatch, IAM OIDC), GitHub Actions CI/CD, Dockerfiles, Compose.

App code lives in `devflow/` (layout preserved); automation/docs at root.
**Assumptions:** portfolio/reference platform — demo-grade auth posture is
documented, not silently shipped as "secure"; no new paid services; the AWS
Terraform path is the intended production deployment (completed, see below);
license changed to **GNU GPL-3.0-or-later** per explicit user instruction.

## Baseline (before, commit `bc04d9e`, Python 3.12.3 / Node 24)

| Check | Result |
|---|---|
| pytest user-service | **collection ERROR** (`OperationalError` connecting to default Postgres at import) — 0 run |
| pytest product-service | **collection ERROR** (same cause) — 0 run |
| …with `DATABASE_URL=sqlite://` forced | 10 + 11 passed, 91% / 91% coverage |
| Frontend tests | none (no test runner in package.json) |
| Frontend Docker build | **fails**: `npm ci` requires a lockfile; none committed |
| Frontend in Compose/Terraform/CI | **absent** — UI unreachable in the deployed stack |
| CI | workflow nested at `devflow/.github/workflows/` — GitHub never ran it |
| `terraform validate` | **fails**: pre-existing invalid HCL (semicolons in dashboard widgets, single-line multi-arg blocks) |
| Ruff (default) / Makefile lint | 48 findings / flake8 errors + 8 files black would reformat |
| pip-audit (pinned 2024 FastAPI stack) | **multiple advisories** (starlette 0.36.3: PYSEC-2026-161/248/249/1941/1943/2280/2281…) |
| npm audit (prod) | 2 vulnerabilities (react-router) |

## Findings and fixes

### P0 — broken / security-critical

| # | Finding | Fix |
|---|---|---|
| 1 | CI workflow nested under `devflow/.github/` — never executed by GitHub | Moved to repo-root `.github/workflows/ci.yml` (working-directory `devflow`), paths/jobs fixed, permissions least-privilege added |
| 2 | Both test suites fail at *collection* without a live Postgres: `create_all()` at import + pool args invalid for SQLite | Lifespan-managed startup (import never connects), SQLite-safe engine factory, `postgresql+psycopg2://` normalisation for SQLAlchemy 2.1; suites now pass env-free |
| 3 | Frontend Docker build broken (`npm ci`, no lockfile) | Committed `package-lock.json`; `npm ci` verified |
| 4 | Frontend absent from Compose, CI images, and Terraform — deployed stack had no UI | Compose `frontend` service; CI frontend job + ECR image; Terraform frontend ECR repo, ECS service, ALB target group, listener default → frontend |
| 5 | ECS task health checks ran `curl`, which does not exist in `python:*-slim` — every task would fail health checks and circuit-breaker rollback | `python3 -c urllib…` (mirrors image HEALTHCHECK) |
| 6 | CI pushed `:latest` into **IMMUTABLE** ECR repos — second deploy would be rejected | SHA-tag-only pushes; deploy job registers a new task-definition revision per service with the SHA image |
| 7 | `terraform validate` failed on pre-existing invalid HCL | Fixed widget semicolons + single-line blocks; `fmt` + `validate` clean, now gated in CI |
| 8 | CORS default `allow_origins="*"` with `allow_headers=["*"]` on unauthenticated CRUD APIs | Allowlist from validated settings (localhost dev origins default), `allow_credentials=False`, headers narrowed to Content-Type |

### P1 — correctness / reliability

| # | Finding | Fix |
|---|---|---|
| 9 | `ProductUpdate` had no validators — PUT could write negative price/stock | Same validators as create (+ rounding) |
| 10 | Stock adjustment was read-modify-write (race → lost updates / oversell) | Atomic `UPDATE … WHERE stock + delta >= 0` with rowcount check |
| 11 | Username validator let spaces through (strip-then-isalnum); email had no format check | Anchored regex validators for both |
| 12 | Frontend nginx proxied to compose service names that don't exist in ECS (no service discovery) | Env-templated nginx (`USER_API_UPSTREAM`/`PRODUCT_API_UPSTREAM`): service names in Compose, ALB DNS in ECS |
| 13 | Frontend ran stock nginx as root on :80 | `nginx-unprivileged` on :8080 + security headers + `server_tokens off` |
| 14 | Deprecated `@app.on_event`, class-based Pydantic config (warnings; removed in new majors) | Lifespan handlers, `SettingsConfigDict`, `model_dump` (already v2) |
| 15 | Prod deps included pytest/httpx/alembic (unused) in runtime images | Split `requirements.txt` (runtime) / `requirements-dev.txt`; upgraded pinned stack 2024→current tested versions; pip-audit clean |
| 16 | RDS/ALB deletion protection off; HTTP-only listener despite 443 SG rules | Var-gated defaults `true` (set false for throwaway demos); optional ACM HTTPS listener + HTTP→301 redirect when `certificate_arn` set |

### P2 — polish / tracked
- No authentication/authorization on CRUD endpoints (see OWASP A01 — documented trust boundary; add real auth before handling real user PII).
- `price` is `Float` (money) — migrate to `NUMERIC(12,2)` with a data migration if this becomes real commerce.
- `create_all` shorthand remains behind `CREATE_TABLES_ON_STARTUP` (default on); production should adopt Alembic migrations (dependency removed from runtime until migrations exist).
- Soft-deleted rows still returned by `GET /{id}` (existing, tested behaviour — decide if intended).
- Dev-only npm advisories (vite/vitest/esbuild tooling) remain; production deps audit clean. `npm audit --omit=dev` is the CI gate.
- Frontend bundle +9.4% JS (186.7→204.3 kB) from the react-router v6→v7 security upgrade — accepted trade-off, documented in BENCHMARKS.md.

## Not tested / honest limits
- No AWS account: Terraform is `fmt`+`validate` clean, but
  apply/ECS deploy were **not executed**. First real deploy needs: bootstrap
  `:latest` images once (immutable ECR), S3 state bucket + DynamoDB lock
  table, `terraform.tfvars` (gitignored), GitHub secrets (`AWS_ACCOUNT_ID`,
  `AWS_DEPLOY_ROLE_ARN`).
- Docker image builds could not reach registries from this sandbox
  (`docker buildx --check` passes; CI builds on GitHub runners).
- Frontend not browser-tested; covered by Vitest component/API tests + production build.

## Post-audit addition — authentication & rate limiting (same branch)

Requested after the initial audit. Implemented: PBKDF2-HMAC-SHA256 password
hashing (600k iterations, per-user salt, constant-time verify, dummy-hash
timing mitigation), optional password on registration, `POST /api/v1/auth/login`
(10/min/IP), 30-min HS256 JWTs verified statelessly by **both** services via
shared `JWT_SECRET` (Terraform Secrets Manager + ECS `secrets` injection;
production startup **fails fast** without a ≥32-char secret; dev runs open
with a warning when unset). All CRUD endpoints require a valid bearer token
(401 otherwise); `/health`, registration and login stay public by necessity.
Rate limiting: global 120/min/IP counting middleware (health-exempt;
`slowapi`'s middleware can't see FastAPI 0.168 `_IncludedRouter` handlers —
verified empirically, hence the explicit middleware) + slowapi decorators
on login/register. Frontend: Login page, token-aware API client, route
guard, 401→logout redirect, password field on user creation.
Known limits: stateless tokens can't be individually revoked before expiry;
`role` column stored but not yet enforced (any authenticated user can CRUD —
add admin gating before multi-tenant use); pre-auth accounts have
`password_hash=NULL` and cannot log in until a password is set;
`create_all` will not add the new columns to pre-existing production tables
(run an `ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)` /
`role VARCHAR(20) NOT NULL DEFAULT 'user'`, or adopt Alembic — tracked).

## Gates after the upgrade
lint **ok** (ruff E,F,I,UP,B,S) | format **ok** | backend tests **ok**
(63 passed, env-free) | frontend tests **ok** (9 passed) | coverage
**91% / 90%** (gate 85%) | pip-audit **clean** | npm prod audit **0 vulns** |
bandit **0 issues** | terraform **fmt+validate ok** | build/run: TestClient
suites + Vite build **ok**, AWS deploy **not executed** (no account).
