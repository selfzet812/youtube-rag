.PHONY: help install install-dev test lint format clean run docker-build docker-up docker-down

help:  ## Show this help message
	@echo "YouTube RAG Assistant - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install production dependencies
	pip install -r requirements.txt

install-dev:  ## Install development dependencies
	pip install -e ".[dev]"
	pre-commit install

test:  ## Run tests with coverage
	pytest tests/ -v --cov=src --cov-report=term-missing --cov-report=html

test-fast:  ## Run tests without coverage
	pytest tests/ -v

lint:  ## Run linters (ruff, mypy)
	ruff check .
	mypy src/ --ignore-missing-imports

format:  ## Format code with black and ruff
	black .
	ruff check . --fix

type-check:  ## Run type checker
	mypy src/ --ignore-missing-imports

security:  ## Run security scan
	bandit -r src/ -ll

clean:  ## Clean up generated files
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage dist build *.egg-info

run:  ## Run bot in development mode
	python main_optimized.py

run-prod:  ## Run bot in production mode
	ENVIRONMENT=production python main_optimized.py

docker-build:  ## Build Docker image
	docker build -t youtube-rag-assistant:latest .

docker-up:  ## Start Docker containers
	docker-compose up -d

docker-down:  ## Stop Docker containers
	docker-compose down

docker-logs:  ## View Docker logs
	docker-compose logs -f

check:  ## Run all checks (lint, type-check, test)
	@echo "Running all checks..."
	@make lint
	@make type-check
	@make test

pre-commit:  ## Run pre-commit hooks on all files
	pre-commit run --all-files

requirements:  ## Generate requirements.txt from pyproject.toml
	pip-compile pyproject.toml -o requirements.txt

setup:  ## Initial project setup
	@echo "Setting up YouTube RAG Assistant..."
	@pip install -e ".[dev]"
	@pre-commit install
	@cp .env.example .env
	@echo "✅ Setup complete! Edit .env with your API keys"

docs:  ## Generate documentation
	@echo "Documentation available in:"
	@echo "  - README_V2.md"
	@echo "  - ARCHITECTURE.md"
	@echo "  - CONTRIBUTING.md"

version:  ## Show version
	@python -c "import sys; sys.path.insert(0, 'src'); from __init__ import __version__; print(f'v{__version__}')"

health-check:  ## Check system health
	python -c "from rag_engine_optimized import YouTubeBrain; print('✅ All imports OK')"
