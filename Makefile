.PHONY: install dev test lint format clean build docker-build docker-push deploy-dev deploy-staging deploy-prod terraform-init terraform-plan terraform-apply

# Python environment
PYTHON := python3
PIP := pip

# Docker settings
REGISTRY := gcr.io
PROJECT_ID ?= your-project-id
IMAGE_NAME := langchain-agent
TAG ?= latest

# Terraform settings
TF_ENV ?= dev

install:
	$(PIP) install -e .

dev:
	$(PIP) install -e ".[dev]"
	pre-commit install

test:
	pytest tests/ -v --cov

lint:
	ruff check .
	mypy cli/ templates/ shared/

format:
	ruff format .
	ruff check --fix .

clean:
	rm -rf build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build:
	$(PYTHON) -m build

# Docker commands
docker-build:
	docker build -t $(REGISTRY)/$(PROJECT_ID)/$(IMAGE_NAME):$(TAG) .

docker-push:
	docker push $(REGISTRY)/$(PROJECT_ID)/$(IMAGE_NAME):$(TAG)

# Template-specific commands
template-langchain-dev:
	cd templates/langchain_base && docker-compose up -d

template-langgraph-dev:
	cd templates/langgraph_base && docker-compose up -d

template-deepagents-dev:
	cd templates/deepagents_base && docker-compose up -d

# Terraform commands
terraform-init:
	cd shared/terraform/environments/$(TF_ENV) && terraform init

terraform-plan:
	cd shared/terraform/environments/$(TF_ENV) && terraform plan

terraform-apply:
	cd shared/terraform/environments/$(TF_ENV) && terraform apply

terraform-destroy:
	cd shared/terraform/environments/$(TF_ENV) && terraform destroy

# Deployment shortcuts
deploy-dev:
	$(MAKE) terraform-apply TF_ENV=dev

deploy-staging:
	$(MAKE) terraform-apply TF_ENV=staging

deploy-prod:
	$(MAKE) terraform-apply TF_ENV=prod

# CLI shortcuts
create-langchain:
	langchain-starter create $(NAME) --template langchain_base

create-langgraph:
	langchain-starter create $(NAME) --template langgraph_base

create-deepagents:
	langchain-starter create $(NAME) --template deepagents_base

# Help
help:
	@echo "Available targets:"
	@echo "  install           - Install package"
	@echo "  dev               - Install with dev dependencies"
	@echo "  test              - Run tests"
	@echo "  lint              - Run linters"
	@echo "  format            - Format code"
	@echo "  clean             - Clean build artifacts"
	@echo "  build             - Build package"
	@echo "  docker-build      - Build Docker image"
	@echo "  docker-push       - Push Docker image"
	@echo "  terraform-init    - Initialize Terraform"
	@echo "  terraform-plan    - Plan Terraform changes"
	@echo "  terraform-apply   - Apply Terraform changes"
	@echo "  deploy-dev        - Deploy to dev environment"
	@echo "  deploy-staging    - Deploy to staging environment"
	@echo "  deploy-prod       - Deploy to production environment"
