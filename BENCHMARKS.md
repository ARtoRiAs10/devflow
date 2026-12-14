# Benchmarks — before/after production upgrade

Reproduce: `cd devflow && python benchmarks/bench.py --repeat 5 --json out.json`
(before: `benchmarks/before.json`, after: `benchmarks/after.json` — same
harness, throwaway SQLite, TestClient in-process; includes TestClient overhead).

## Headline metrics

| Metric | Before | After | Δ |
|---|---|---|---|
| Backend tests (default env, as CI runs them) | **0 run — collection ERROR both services** | **48 passed** (25 user + 23 product) | broken → green |
| Backend tests (with forced `DATABASE_URL=sqlite`) | 21 passed | 48 passed | +27 |
| Frontend tests | 0 (no runner) | **7 passed** (Vitest) | new |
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
| user-service `GET /health` | 8.58 ms | 23.65 ms | first-hit warmup dominates; see samples in after.json |
| user-service `GET /api/v1/users/?limit=50` | 6.55 ms | 6.40 ms | −2% |
| user-service `GET /{id}` (404) | 2.95 ms | 4.94 ms | noise at ms scale |
| product-service `GET /health` | 8.69 ms | 8.02 ms | −8% |
| product-service `GET /api/v1/products/?limit=50` | 6.00 ms | 6.59 ms | +10% |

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
