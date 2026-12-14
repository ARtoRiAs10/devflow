# Contributing

## Layout
App code lives in `devflow/` (two FastAPI services + React frontend + Terraform);
CI/docs live at the repo root. Python 3.11+, Node 20+.

## Setup & checks

```bash
cd devflow/services/user-service && pip install -r requirements-dev.txt
cd ../product-service && pip install -r requirements-dev.txt
cd ../../frontend && npm ci

make test      # backend suites (env-free, in-memory SQLite) + frontend Vitest
make lint      # ruff check + format
cd terraform && terraform fmt -check -recursive && terraform validate  # after init -backend=false
```

CI (`.github/workflows/ci.yml`) runs exactly these gates plus pip-audit,
bandit, production `npm audit`, and Docker builds. Coverage gate: 85% per service.

## Conventions
- Conventional commits; small, single-purpose PRs. Dependabot handles dep bumps weekly.
- New endpoint behaviour needs unit tests + a BDD scenario (`*.feature`) where user-visible.
- Stock/price invariants must hold on **update** paths too, not just create — and stock changes must stay atomic (single guarded UPDATE).
- Never commit `.env`, `terraform.tfvars`, state files, or `SKILL.md`. DB credentials in prod come from Secrets Manager only.
- Deterministic tests: in-memory SQLite via `tests/conftest.py`, seeded fixtures, no network.
