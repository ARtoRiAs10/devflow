"""In-process API benchmarks for both DevFlow services (TestClient).

Run from devflow/:  python benchmarks/bench.py --repeat 5 --json out.json
Each service runs in its own subprocess (both packages are named ``app``)
against a throwaway SQLite file in a temp dir. Numbers include TestClient
overhead; before/after runs use the identical harness.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

RUNNER = r"""
import json, os, statistics, sys, time
svc = sys.argv[1]
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "services", svc))
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/bench-%s.db" % svc)
os.environ.setdefault("JWT_SECRET", "bench-secret-at-least-32-chars-long")
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db
from app.models import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
Sess = sessionmaker(bind=eng, autocommit=False, autoflush=False)
Base.metadata.create_all(bind=eng)
def ov():
    db = Sess()
    try: yield db
    finally: db.close()
app.dependency_overrides[get_db] = ov
c = TestClient(app, raise_server_exceptions=False)
# Authenticate (register+login on user-service; mint an equivalent token
# directly on product-service, which shares JWT_SECRET verification).
if svc == "user-service":
    _creds = {"username": "benchuser", "password": "bench-password-123"}
    c.post("/api/v1/users/", json={"email": "bench@example.com", **_creds})
    _r = c.post("/api/v1/auth/login", json=_creds)
else:
    import jwt as _jwt
    from app.database import settings as _settings
    _secret = _settings.JWT_SECRET or "bench-secret-at-least-32-chars-long"
    _tok_direct = _jwt.encode({"sub": "1", "username": "bench"}, _secret, algorithm="HS256")
    _r = type("R", (), {"json": lambda self: {"access_token": _tok_direct}})()
_tok = _r.json().get("access_token", "")
c.headers.update({"Authorization": f"Bearer {_tok}"})
prefix = "/api/v1/users" if svc == "user-service" else "/api/v1/products"
if svc == "user-service":
    payload = {"email": "bench@example.com", "username": "benchuser", "full_name": "Bench"}
else:
    payload = {"name": "Bench Widget", "price": 9.99, "stock": 10,
               "sku": "BNCH-1", "category": "bench"}
def timed(fn, n):
    samples = []
    for _ in range(n):
        t0 = time.perf_counter(); r = fn(); samples.append(time.perf_counter() - t0)
    return {"mean_s": round(statistics.mean(samples), 5), "min_s": round(min(samples), 5),
            "status": r.status_code, "samples_s": [round(s, 5) for s in samples]}
out = {}
out["health"] = timed(lambda: c.get("/health"), int(sys.argv[2]))
for i in range(50):
    p = dict(payload)
    if svc == "user-service":
        p["email"] = f"b{i}@example.com"; p["username"] = f"bench{i:03d}"
    else:
        p["sku"] = f"BNCH-{i:03d}"
    c.post(prefix + "/", json=p)
out["list_50"] = timed(lambda: c.get(prefix + "/?limit=50"), int(sys.argv[2]))
out["get_404"] = timed(lambda: c.get(prefix + "/99999"), int(sys.argv[2]))
print("RESULT_JSON=" + json.dumps(out))
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    results = {"repeat": args.repeat, "services": {}}
    for svc in ("user-service", "product-service"):
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(RUNNER.replace("__file__", repr(os.path.join(here, "runner.py"))))
            runner = f.name
        try:
            proc = subprocess.run(  # noqa: S603 - fixed argv (harness)
                [sys.executable, runner, svc, str(args.repeat)],
                cwd=here,
                capture_output=True,
                text=True,
                timeout=600,
            )
        finally:
            os.unlink(runner)
        line = next((ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT_JSON=")), None)
        if line is None:
            results["services"][svc] = {"error": proc.stderr[-1500:]}
        else:
            results["services"][svc] = json.loads(line[len("RESULT_JSON=") :])
    print(json.dumps(results, indent=2))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
