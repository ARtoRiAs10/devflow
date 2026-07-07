# DevFlow — CI/CD Pipeline Automation Platform

> **Amazon SDE 1 Portfolio Project** · Python · Docker · Terraform · GitHub Actions · AWS

A production-grade DevOps project demonstrating two FastAPI microservices deployed to **AWS ECS Fargate** via a fully automated GitHub Actions CI/CD pipeline, with all infrastructure managed as code through Terraform.

---

## Architecture Overview

```
Internet
   │ HTTPS
   ▼
AWS ALB  ──/api/v1/users/*──▶  ECS Fargate: User Service    (:8000)
         ──/api/v1/products/*▶  ECS Fargate: Product Service (:8001)
                                      │
                                      ▼
                               RDS PostgreSQL (private subnet)

GitHub push ──▶ GitHub Actions ──▶ ECR ──── deploy image ──▶ ECS
                (test→scan→build)
                                  CloudWatch (logs + alarms)
```

### AWS services used

| Service | Role |
|---|---|
| ECS Fargate | Serverless container orchestration |
| ECR | Private Docker image registry |
| ALB | HTTP load balancer + path-based routing |
| RDS PostgreSQL | Managed relational database (private subnet) |
| Secrets Manager | DB credentials — never in env vars or source |
| CloudWatch | Structured logs, metric alarms, dashboard |
| IAM + OIDC | Least-privilege roles; GitHub deploys without static keys |
| VPC | Public/private subnet isolation, NAT Gateway |

---

## Project Structure

```
devflow/
├── .github/workflows/main.yml   # CI/CD pipeline (4 jobs)
├── services/
│   ├── user-service/            # FastAPI CRUD for users
│   │   ├── app/
│   │   │   ├── main.py          # FastAPI app + /health endpoint
│   │   │   ├── models.py        # SQLAlchemy User model
│   │   │   ├── schemas.py       # Pydantic request/response schemas
│   │   │   ├── routes.py        # CRUD routes (/api/v1/users)
│   │   │   └── database.py      # Engine, session, settings
│   │   ├── tests/test_routes.py # 10 pytest tests (in-memory SQLite)
│   │   ├── Dockerfile           # Multi-stage build
│   │   └── requirements.txt
│   └── product-service/         # FastAPI CRUD for products + stock management
│       ├── app/                 # (same structure as user-service)
│       ├── tests/test_routes.py # 11 pytest tests
│       └── Dockerfile
├── terraform/                   # All AWS infrastructure as code
│   ├── main.tf                  # Provider + S3 backend
│   ├── variables.tf
│   ├── outputs.tf
│   ├── vpc.tf                   # VPC, subnets, security groups
│   ├── ecr.tf                   # ECR repos + lifecycle policies
│   ├── ecs.tf                   # Cluster, task defs, services, auto-scaling
│   ├── alb.tf                   # ALB + target groups + listener rules
│   ├── rds.tf                   # PostgreSQL + Secrets Manager
│   ├── iam.tf                   # ECS roles + GitHub OIDC role
│   └── cloudwatch.tf            # Log groups, alarms, dashboard
├── scripts/
│   ├── deploy.sh                # Manual ECS deployment
│   └── health-check.sh          # Ping /health on all services
├── docker-compose.yml           # Local development (all services + Postgres)
├── docker-compose.test.yml      # CI test-only compose file
├── Makefile                     # Convenience commands
└── .env.example                 # Sample env vars
```

---

## Quick Start — Local Development

### Prerequisites

| Tool | Version |
|---|---|
| Docker Desktop | 24+ |
| Python | 3.11+ |
| make | any |

### 1 · Clone and start

```bash
git clone https://github.com/YOUR_USERNAME/devflow.git
cd devflow

# Start Postgres + both services (with hot-reload)
make up
```

Services will be available at:

- **User Service** → http://localhost:8000/docs
- **Product Service** → http://localhost:8001/docs
- **Postgres** → `localhost:5432` (user: `devflow`, pass: `devflow_local`)

### 2 · Run tests

```bash
# No Docker needed — uses in-memory SQLite
make test
```

### 3 · Lint

```bash
make lint
```

### 4 · Stop

```bash
make down
```

---

