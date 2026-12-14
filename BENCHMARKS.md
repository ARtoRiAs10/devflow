# Benchmarks — before/after production upgrade

Reproduce: `cd devflow && python benchmarks/bench.py --repeat 5 --json out.json`
(before: `benchmarks/before.json`, after: `benchmarks/after.json` — same
harness, throwaway SQLite, TestClient in-process; includes TestClient overhead).

## Headline metrics

| Metric | Before | After | Δ |
|---|---|---|---|
| Backend tests (default env, as CI runs them) | **0 run — collection ERROR both services** | **63 passed** (34 user + 29 product) | broken → green |
| Backend tests (with forced `DATABASE_URL=sqlite`) | 21 passed | 63 passed | +42 |
| Frontend tests | 0 (no runner) | **9 passed** (Vitest, incl. token handling) | new |
| Coverage (user / product) | 91% / 91% (sqlite-forced only) | 91% / 90% with 85% CI gate | gate added |
| Ruff findings | 48 (default rules) | **0** (E,F,I,UP,B,S) | −100% |
| pip-audit (runtime deps) | multiple advisories (starlette stack) | **0** | fixed by upgrade |
| npm audit (production deps) | 2 vulnerabilities | **0** | fixed (react-router v7) |
| Frontend Docker build | **fails** (`npm ci`, no lockfile) | builds (lockfile committed) | fixed |
| `terraform validate` | **fails** (invalid HCL) | **valid** | fixed |
| CI | nested workflow — never ran | root CI: test/frontend/terraform/security/build/deploy | fixed |

## Micro-benchmarks (TestClient, repeat=5, mean)

| Scenario | Before | After | Δ |
|---|---|---|---|
| user-service `GET /health` | 8.58 ms | 5.09 ms | noise at ms scale (see samples) |
| user-service `GET /api/v1/users/?limit=50` | 6.55 ms | 7.41 ms | +13% (auth+limiter overhead, noise) |
| user-service `GET /{id}` (404) | 2.95 ms | 16.17 ms | first-hit variance; ms-scale noise |
| product-service `GET /health` | 8.69 ms | 9.04 ms | ~0% |
| product-service `GET /api/v1/products/?limit=50` | 6.00 ms | 8.82 ms | +47% (harness/auth overhead) |

**No performance claim:** the upgrade's wins are correctness (suites now run at
all), security (0 known-vulnerable prod deps), and deployability — not latency.
TestClient timings at single-digit ms are dominated by harness/framework
overhead; the FastAPI/Starlette major upgrade changed that overhead profile.

## Frontend build (Vite, this machine)

| | Before (`npm install`) | After (`npm ci`, locked) | Δ |
|---|---|---|---|
| `npm ci` | **fails** (no lockfile) | works | fixed |
| Vite build time | 1.92 s | 2.60 s | +0.7 s |
| JS bundle | 186.7 kB (58.3 kB gzip) | 204.3 kB (64.4 kB gzip) | +9.4% (react-router v7 security fix) |
| CSS bundle | 15.6 kB | 15.6 kB | 0% |
