# Deployment — DevFlow

Two supported paths. The **AWS Terraform path is the intended production
deployment** (this repo's raison d'être); Compose is the local/VM path.

## Path 1 — Local / single VM (Docker Compose)

```bash
cd devflow
cp .env.example .env        # optional; dev defaults work as-is
docker compose up -d        # postgres + user-service + product-service + frontend
# UI http://localhost:3000 · APIs :8000/docs, :8001/docs
make test                   # env-free backend suites + frontend tests
```

Works on any Docker host (laptop, DigitalOcean Droplet, etc.). Frontend
nginx proxies `/api/*` to the service containers by name.

## Path 2 — AWS (Terraform + ECS Fargate)

Architecture: ALB (default → frontend, `/api/v1/users*` → user TG,
`/api/v1/products*` → product TG) → ECS Fargate tasks in private subnets →
RDS PostgreSQL (private, Secrets Manager URL injection). Full detail:
`terraform/` + root README diagram.

### One-time bootstrap (in order — chicken-and-egg with immutable ECR)
1. Create the Terraform state backend it expects: S3 bucket
   `devflow-terraform-state` (Block Public Access, versioning + SSE on) and
   DynamoDB table `devflow-terraform-locks` (partition key `LockID`).
2. Copy `terraform/terraform.tfvars.example` → `terraform.tfvars` (gitignored):
   set `aws_account_id`, `github_org_repo`, and real AZs for your region.
3. `terraform apply` once — creates ECR repos (empty), ECS services will
   fail until images exist; that's expected.
4. Push bootstrap `:latest` images once (repo is immutable after first push
   of that tag — CI then only pushes SHA tags):
   ```bash
   aws ecr get-login-password | docker login --username AWS --password-stdin <acct>.dkr.ecr.us-east-1.amazonaws.com
   for s in user-service product-service; do
     docker build -t <acct>.dkr.ecr.us-east-1.amazonaws.com/devflow-${s%%-service}:latest devflow/services/$s
     docker push <acct>.dkr.ecr.us-east-1.amazonaws.com/devflow-${s%%-service}:latest
   done
   docker build -t <acct>.dkr.ecr.us-east-1.amazonaws.com/devflow-frontend:latest devflow/frontend
   docker push <acct>.dkr.ecr.us-east-1.amazonaws.com/devflow-frontend:latest
   ```
5. GitHub repo secrets: `AWS_ACCOUNT_ID`, `AWS_DEPLOY_ROLE_ARN` (from
   `terraform output` / IAM role `devflow-github-deploy`, OIDC).

### Ongoing deploys
Push to `main` → CI: backend tests (85% gate) → frontend test/build/audit →
Terraform fmt/validate → bandit/pip-audit/Trivy → build SHA images → deploy
job registers new task-definition revisions with the SHA images and rolls
all three ECS services (circuit breaker auto-rollback on failed health checks).

### HTTPS
Create an ACM certificate for your domain (DNS validation, same region),
set `certificate_arn` in tfvars, re-apply: the 443 listener appears and
HTTP 301-redirects to HTTPS. Without it the stack is HTTP-only (demo mode).

### Teardown
`terraform destroy` (with default deletion protections you must first set
`rds_deletion_protection=false`/`alb_deletion_protection=false` — by design).

## Not yet done (tracked)
- Alembic migrations (schema currently via `create_all` behind
  `CREATE_TABLES_ON_STARTUP`); WAF/rate-limiting; image signing; multi-AZ RDS.
