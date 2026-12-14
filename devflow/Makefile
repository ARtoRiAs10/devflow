.PHONY: help up down logs test lint build clean tf-init tf-plan tf-apply deploy

# ── Help ─────────────────────────────────────────────────────────────────────
help:
	@echo ""
	@echo "  DevFlow — Makefile Commands"
	@echo "  ─────────────────────────────────────────────────────"
	@echo "  Local development"
	@echo "    make up          Start all services + Postgres"
	@echo "    make down        Stop and remove containers"
	@echo "    make logs        Tail logs for all services"
	@echo "    make build       Rebuild Docker images"
	@echo "    make clean       Remove containers, volumes, images"
	@echo ""
	@echo "  Testing"
	@echo "    make test        Run full test suite (pytest, in-memory DB)"
	@echo "    make lint        Ruff check + format"
	@echo ""
	@echo "  AWS Infrastructure (requires Terraform + AWS creds)"
	@echo "    make tf-init     terraform init"
	@echo "    make tf-plan     terraform plan"
	@echo "    make tf-apply    terraform apply (with auto-approve)"
	@echo "    make tf-destroy  terraform destroy"
	@echo ""
	@echo "  Deployment"
	@echo "    make deploy      Force new ECS rolling deployment"
	@echo "  ─────────────────────────────────────────────────────"

# ── Local dev ─────────────────────────────────────────────────────────────────
up:
	docker compose up -d
	@echo ""
	@echo "  Services running:"
	@echo "    User Service    → http://localhost:8000/docs"
	@echo "    Product Service → http://localhost:8001/docs"
	@echo "    PostgreSQL      → localhost:5432"

down:
	docker compose down

logs:
	docker compose logs -f

build:
	docker compose build --no-cache

clean:
	docker compose down -v --remove-orphans
	docker image prune -f

# ── Testing ───────────────────────────────────────────────────────────────────
test:
	@echo "── Testing user-service ─────────────────────"
	cd services/user-service && \
		pip install -r requirements-dev.txt -q && \
		pytest tests/ -q --cov=app --cov-report=term-missing --cov-fail-under=85
	@echo ""
	@echo "── Testing product-service ──────────────────"
	cd services/product-service && \
		pip install -r requirements-dev.txt -q && \
		pytest tests/ -q --cov=app --cov-report=term-missing --cov-fail-under=85
	@echo ""
	@echo "── Testing frontend ─────────────────────────"
	cd frontend && npm ci --no-audit --no-fund && npm test

lint:
	pip install ruff -q
	ruff check services/
	ruff format --check services/

# ── Terraform ─────────────────────────────────────────────────────────────────
tf-init:
	cd terraform && terraform init

tf-plan:
	cd terraform && terraform plan -var-file=terraform.tfvars

tf-apply:
	cd terraform && terraform apply -var-file=terraform.tfvars -auto-approve

tf-destroy:
	cd terraform && terraform destroy -var-file=terraform.tfvars

# ── AWS deploy (manual trigger) ───────────────────────────────────────────────
deploy:
	@echo "Forcing new ECS deployment..."
	aws ecs update-service --cluster devflow-cluster --service devflow-user-service --force-new-deployment
	aws ecs update-service --cluster devflow-cluster --service devflow-product-service --force-new-deployment
	@echo "Waiting for services to stabilise..."
	aws ecs wait services-stable --cluster devflow-cluster \
		--services devflow-user-service devflow-product-service
	@echo "Deployment complete."
