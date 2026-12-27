PYTHON ?= python3

.PHONY: help portal test verify demo-e2e scaffold-go scaffold-python scaffold-worker up down bootstrap demo-guardrails

help:
	@echo "DevForge IDP — Available Targets:"
	@echo "  make portal           Start DevForge Self-Service Web Portal on :8000"
	@echo "  make test             Run Portal pytest suite"
	@echo "  make verify           Run full local YAML/JSON/Terraform/Scaffolder verification"
	@echo "  make demo-e2e         Run timed 'Zero to Production' E2E demo script"
	@echo "  make scaffold-go      Scaffold a sample Go REST API into ./generated-services"
	@echo "  make scaffold-python  Scaffold a sample Python FastAPI service into ./generated-services"
	@echo "  make scaffold-worker  Scaffold a sample Go Async Worker into ./generated-services"
	@echo "  make up               Start local Portal + Prometheus + Grafana via Docker Compose"
	@echo "  make down             Stop local Docker Compose stack"
	@echo "  make bootstrap        Bootstrap local k3d cluster with ArgoCD, Kyverno & Prometheus"
	@echo "  make demo-guardrails  Demonstrate Kyverno blocking a non-compliant root/:latest Pod"

portal:
	PYTHONPATH=portal $(PYTHON) -m devforge.cli serve --host 127.0.0.1 --port 8000

test:
	PYTHONPATH=portal $(PYTHON) -m pytest portal/tests -v

verify:
	$(PYTHON) scripts/verify-all.py

demo-e2e:
	$(PYTHON) scripts/demo-zero-to-prod.py

scaffold-go:
	PYTHONPATH=portal $(PYTHON) -m devforge.cli create-service --name order-demo-api --template go-rest-api --owner team-orders --cost-center cc-commerce-01

scaffold-python:
	PYTHONPATH=portal $(PYTHON) -m devforge.cli create-service --name ml-scoring-api --template python-fastapi --owner team-data --cost-center cc-ai-01

scaffold-worker:
	PYTHONPATH=portal $(PYTHON) -m devforge.cli create-service --name email-demo-worker --template go-worker --owner team-comms --cost-center cc-platform-02

up:
	docker compose up -d --build

down:
	docker compose down

bootstrap:
	bash scripts/bootstrap-local.sh

demo-guardrails:
	bash scripts/demo-guardrails.sh
