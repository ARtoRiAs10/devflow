# OWASP checklist — DevFlow

Checked 2026-12-14 (OWASP Top 10 2021). ✅ addressed · ⚠️ partial · N/A.

## A01 Broken Access Control
| Item | Status | Evidence |
|---|---|---|
| Authentication now required on all CRUD endpoints (JWT bearer, PBKDF2 passwords) | ⚠️ partial | Login/register/health public by necessity; **authorization still coarse** — any authenticated user can CRUD everything (`role` stored, not enforced; no per-token revocation). Next: admin gating + httpOnly cookies |
| CORS previously `*` on unauthenticated CRUD | ✅ fixed | Explicit allowlist via `ALLOWED_ORIGINS` (localhost defaults), credentials off, headers narrowed |
| Docs exposed in production | ✅ | `/docs` disabled when `ENVIRONMENT=production`; redoc always off |
| Soft-deleted rows still fetchable by id | ⚠️ | Existing tested behaviour; decide intent before real data |

## A02 Cryptographic Failures
| Secrets in code/history | ✅ | DB password generated (`random_password`) → Secrets Manager → ECS secrets; grep clean; `.env`/`tfvars` gitignored |
| TLS in transit | ⚠️ | Optional ACM HTTPS listener + redirect (`certificate_arn`); HTTP-only until set. RDS storage encrypted ✅ |
| Local dev passwords (`devflow_local`) | ⚠️ | Compose-only defaults, env-overridable; never reuse outside local dev |

## A03 Injection
| SQL injection | ✅ | SQLAlchemy parameterised queries throughout; no string-built SQL (stock update uses bound params) |
| XSS (frontend) | ✅ | React escaping; zero `dangerouslySetInnerHTML`; nginx nosniff/frame headers |
| Shell/command injection | ✅ | No shell calls with user input; scripts use quoted vars |

## A04 Insecure Design
| Input validation | ✅ | Pydantic validators on create **and update** (negative price/stock regression-tested); username/email formats; pagination bounds (limit ≤ 100) |
| Stock integrity under concurrency | ✅ | Atomic guarded UPDATE (`stock + delta >= 0`) |
| Resource exhaustion | ⚠️ | Pagination capped; no rate limiting (add at ALB/WAF or app layer before public launch) |

## A05 Security Misconfiguration
| Container user | ✅ | Backends non-root (`app`); frontend `nginx-unprivileged` :8080 |
| ALB/ECR/RDS exposure | ✅ | RDS private (`publicly_accessible=false`), SGs least-privilege by source SG; ECR scan-on-push + IMMUTABLE tags |
| Terraform deletion protection | ✅ | RDS/ALB default `true` (var-gated for demos) |
| Verbose errors | ✅ | FastAPI default 422/404 bodies only; health returns generic "Database unavailable" |

## A06 Vulnerable & Outdated Components
| Backend deps | ✅ | Upgraded (FastAPI/Starlette stack); pip-audit strict clean in CI |
| Frontend prod deps | ✅ | react-router v7; `npm audit --omit=dev` 0 vulns (CI gate) |
| Dev tooling (vite/vitest/esbuild) | ⚠️ | Advisories remain dev-only (not shipped in bundle/image runtime path beyond build); Dependabot tracks |
| Base images | ⚠️ | `python:3.11-slim`/`node:20-alpine` tags (Dependabot docker); pin digests for stricter prod |

## A07 Identification & Authentication Failures
| Auth mechanisms | ⚠️ N/A until auth exists | No credential endpoints to brute-force; adding auth must include rate-limit/lockout design (see A04) |

## A08 Software & Data Integrity Failures
| CI/CD integrity | ✅ | OIDC to AWS (no static keys), least-privilege `permissions`, SHA-pinned image tags (immutable ECR), Trivy scan gates deploy |
| Terraform state | ⚠️ | S3 backend + DynamoDB lock + encrypt declared; bucket must be created (versioning/ SSE) before first apply — see deployment.md |
| Image provenance | ⚠️ | No signing (cosign/SLSA) yet; ECR scan-on-push only |

## A09 Security Logging & Monitoring Failures
| Audit logging | ⚠️ | Structured JSON logs → CloudWatch; CRUD mutations are **not** audit-logged per-actor (no identities yet) |
| Alerting | ✅ | CloudWatch alarms (ECS CPU, ALB 5xx, RDS CPU/storage); dashboard |

## A10 SSRF
| Server-side requests to user-controlled URLs | ✅ N/A | No URL fetching from input; nginx proxies fixed upstream envs (operator-controlled, not user input) |

## IaC-specific (Module I)
| IAM least privilege | ✅ | Task execution role scoped to the one secret; GitHub deploy role scoped to ECR push + ECS describe/update/register + PassRole on the two ECS roles; OIDC subject pinned to this repo |
| Public subnets | ⚠️ | ALB in public subnets (by design); tasks/RDS private; NAT for egress |
