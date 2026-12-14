# DevFlow — CI/CD Pipeline Automation Platform

> **Amazon SDE 1 Portfolio Project** · FastAPI · React · Docker · Terraform · GitHub Actions · AWS

Two FastAPI microservices (users, products) + React frontend, deployed to
**AWS ECS Fargate** behind an ALB via a GitHub Actions CI/CD pipeline —
all infrastructure as Terraform. **Production-grade upgraded in 1.4.0**
(branch `production-grade-upgrade`): the nested CI that never ran now runs
from the repo root, both test suites pass env-free (they previously failed
at collection), the frontend actually deploys (Compose + ECS), Terraform
validates, and production dependencies audit clean. Details:
[AUDIT.md](AUDIT.md). License: **GNU GPL-3.0-or-later** (changed from Apache-2.0).

```
Internet ──HTTPS──▶ ALB ──/───────────────▶ ECS: Frontend (nginx+React :8080)
                        ├──/api/v1/users/*─▶ ECS: User Service    (:8000)
                        └──/api/v1/products▶ ECS: Product Service (:8001)
                                                   │
                                            RDS PostgreSQL (private subnet)
GitHub push ──▶ Actions (test→scan→build→deploy) ──▶ ECR (SHA tags) ──▶ ECS
```

App code lives in `devflow/`; automation and project docs live at the root.

```
devflow/
├── services/user-service/     # FastAPI CRUD (:8000) — app/, tests/ (25), Dockerfile
├── services/product-service/  # FastAPI CRUD + stock (:8001) — app/, tests/ (23), Dockerfile
├── frontend/                  # React+Vite UI, nginx (:8080) — Vitest (7), Dockerfile
├── terraform/                 # AWS: VPC, ALB, ECS, ECR, RDS, Secrets Manager, CloudWatch, IAM/OIDC
├── benchmarks/bench.py        # API micro-benchmark harness
├── docker-compose.yml         # postgres + both APIs + frontend
├── Makefile                   # up/test/lint/tf/deploy convenience targets
└── .env.example
```

## Quick start (local, no AWS needed)

```bash
git clone https://github.com/ARtoRiAs10/devflow.git
cd devflow/devflow
cp .env.example .env        # optional — dev defaults work as-is
docker compose up -d        # Postgres + user-service + product-service + frontend
# UI http://localhost:3000 · User API :8000/docs · Product API :8001/docs
make test                   # backend (in-memory SQLite) + frontend Vitest
make lint                   # ruff
```

Deploying: [docs/deployment.md](docs/deployment.md) (Compose-on-a-VM path and
the full AWS Terraform/ECS bootstrap, including the one-time `:latest` image
push that immutable ECR requires).

## Tests, lint, benchmarks

```bash
cd devflow/services/user-service && pip install -r requirements-dev.txt && pytest -q --cov=app --cov-fail-under=85
cd ../product-service && pip install -r requirements-dev.txt && pytest -q --cov=app --cov-fail-under=85
cd ../../frontend && npm ci && npm test && npm run build
cd .. && python benchmarks/bench.py --repeat 5
```

CI (`.github/workflows/ci.yml`) runs all of the above plus Terraform
fmt/validate, bandit, strict pip-audit, production `npm audit`, Trivy, and —
on `main` — SHA-tagged ECR pushes + rolling ECS deploys via OIDC.

## Benchmark results (before → after the production upgrade)

Full method and caveats: [BENCHMARKS.md](BENCHMARKS.md) (raw data in
`devflow/benchmarks/{before,after}.json`).

| Metric | Before | After | Improvement |
|---|---|---|---|
| Backend tests (as CI runs them, no env) | **0 — collection ERROR** | **63 passed** | broken → green |
| Frontend tests | 0 (no runner) | **9 passed** | new |
| Coverage (user/product) | 91%/91% only with forced SQLite env | 91%/90% **with CI gate 85%** | enforced |
| Frontend Docker build | **fails** (`npm ci`, no lockfile) | works | fixed |
| `terraform validate` | **fails** (invalid HCL) | **valid** | fixed |
| pip-audit (runtime) | multiple advisories | **0** | fixed |
| npm audit (production) | 2 vulnerabilities | **0** | fixed |
| Ruff findings | 48 | **0** | −100% |
| CI | nested workflow — never ran | root CI, 6 jobs | fixed |
| API latency (TestClient) | — | — | **no claim** (see BENCHMARKS.md) |

## What improved (X improved Y by doing Z)

| X (before) | Improved Y (after) | By doing Z |
|---|---|---|
| CI workflow at `devflow/.github/` — GitHub never ran it | Root CI runs test/frontend/terraform/security/build/deploy on every PR | Moving `.github/workflows/ci.yml` to the repo root with `working-directory: devflow` |
| Test suites crashed at collection (`create_all` at import vs absent Postgres) | 48 env-free passing tests | Lifespan-managed startup + SQLite-safe engine factory + driver normalisation |
| Frontend excluded from Compose, CI images, and Terraform | UI deploys everywhere (Compose :3000, ECS behind ALB default action) | Adding the frontend service/ECR repo/ECS service/target group end-to-end |
| `npm ci` build failure (no lockfile) | Reproducible frontend builds | Committing `package-lock.json` |
| ECS health checks called `curl` (absent in slim images) | Tasks can actually become healthy | `python3 urllib` health commands mirroring the image HEALTHCHECK |
| CI pushed `:latest` into IMMUTABLE ECR (2nd deploy would fail) | Repeatable SHA-tag deploys | SHA-only tags + registering new task-definition revisions per deploy |
| `terraform validate` failing on invalid HCL | Valid, fmt-clean config gated in CI | Fixing dashboard-widget semicolons and single-line blocks |
| CORS `*` on unauthenticated CRUD APIs | Explicit origin allowlist | `ALLOWED_ORIGINS` setting (localhost defaults), credentials off |
| Negative price/stock writable via PUT (validators only on create) | Invariants hold on update too (422) | Sharing validators with `ProductUpdate` + regression tests |
| Stock read-modify-write race (lost updates/oversell) | Atomic stock adjustments | Single guarded `UPDATE … WHERE stock + delta >= 0` |
| FastAPI 0.109-era stack with multiple pip-audit advisories | 0 known vulnerabilities | Upgrading pinned deps (FastAPI/SQLAlchemy/Pydantic/Starlette) and splitting runtime/dev requirements |
| react-router prod vulnerabilities | 0 production npm vulnerabilities | react-router-dom v6→v7 (bundle +9.4% JS, accepted) |
| Frontend nginx proxied to Compose-only hostnames (broken in ECS) | One image works in Compose and ECS | Env-templated nginx upstreams (service names vs ALB DNS) |
| HTTP-only listener; deletion protection off | Optional ACM HTTPS + redirect; protection on by default | `certificate_arn` + `*_deletion_protection` variables |

## Security (OWASP)

Full checklist: [docs/owasp-checklist.md](docs/owasp-checklist.md). Headlines:
Secrets Manager-injected DB URL, OIDC deploys (no static AWS keys), private
RDS/subnets, scan-on-push immutable ECR, pip-audit/bandit/Trivy gates.
Authentication (added post-audit): register with a password → login at
`POST /api/v1/auth/login` → 30-min JWT bearer token required on all CRUD
endpoints (both services share `JWT_SECRET`); PBKDF2 password hashing,
generic login errors, **rate limiting** (120/min/IP global, 10/min on
login/register). Production refuses to start without a ≥32-char secret.
Remaining honest gaps: tokens are stateless (no per-token revocation),
no roles enforced yet, and passwords set via the UI only. See
[SECURITY.md](SECURITY.md).

## Docs

- Layout: services in `devflow/services/`, UI in `devflow/frontend/`, IaC in `devflow/terraform/`
- [AUDIT.md](AUDIT.md) · [BENCHMARKS.md](BENCHMARKS.md) · [docs/deployment.md](docs/deployment.md) · [docs/owasp-checklist.md](docs/owasp-checklist.md)
- [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

License: GNU GPL-3.0-or-later (see [LICENSE](LICENSE)).
