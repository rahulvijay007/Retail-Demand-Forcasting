.PHONY: help setup start stop test lint clean demo train predict drift

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Initial setup (copy .env, create directories)
	@echo "Setting up project..."
	@cp -n .env.example .env || true
	@echo "✓ Environment file ready"
	@mkdir -p data/{raw,aggregated,features,models}
	@echo "✓ Data directories created"
	@echo "✓ Setup complete!"

start: ## Start all services
	@echo "Starting services..."
	docker compose up -d
	@echo "✓ Services started"
	@echo ""
	@echo "Access points:"
	@echo "  - MLflow:  http://localhost:5000"
	@echo "  - Grafana: http://localhost:3000 (admin/admin)"
	@echo "  - MinIO:   http://localhost:9001 (minioadmin/minioadmin)"
	@echo "  - API:     http://localhost:8080/docs"

stop: ## Stop all services
	docker compose down

destroy: ## Stop and remove all volumes
	docker compose down -v
	@echo "✓ All data destroyed"

logs: ## Show logs from all services
	docker compose logs -f

test: ## Run all tests
	pytest tests/ -v --cov=src --cov-report=term-missing

test-unit: ## Run unit tests only
	pytest tests/ -v -m "not slow"

test-integration: ## Run integration tests
	docker compose up -d minio postgres kafka mlflow
	sleep 10
	pytest tests/test_integration.py -v
	docker compose down

lint: ## Run linters
	black src/ tests/
	flake8 src/ --max-line-length=100 --extend-ignore=E203
	isort src/ tests/

format: ## Format code
	black src/ tests/
	isort src/ tests/

demo: ## Run complete demo (generate data, train, serve)
	@echo "Running demo..."
	@$(MAKE) demo-data
	@$(MAKE) demo-ingest
	@$(MAKE) demo-features
	@$(MAKE) demo-train
	@echo "✓ Demo complete! Check MLflow at http://localhost:5000"

demo-data: ## Generate demo historical data
	@echo "Generating historical data..."
	docker compose run --rm simulator python -m src.simulator.pos_producer \
		--mode historical \
		--start-date 2024-01-01 \
		--end-date 2024-01-30 \
		--events-per-day 500

demo-ingest: ## Run ingestion for demo data
	@echo "Ingesting data..."
	docker compose run --rm ingestion python -m src.ingestion.ingest \
		--mode backfill \
		--start-date 2024-01-01 \
		--end-date 2024-01-30

demo-features: ## Build features for demo
	@echo "Building features..."
	docker compose run --rm -e PYTHONPATH=/app ingestion \
		python -m src.features.build_features \
		--start-date 2024-01-01 \
		--end-date 2024-01-30

demo-train: ## Train model on demo data
	@echo "Training model..."
	docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
		ingestion python -m src.training.train --run-name demo_training

train: ## Train model (requires features to be built)
	docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
		ingestion python -m src.training.train

promote: ## Promote model to production (set RUN_ID=xxx)
	docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
		ingestion python -m src.training.validate --run-id $(RUN_ID) --auto-promote

predict: ## Test prediction API
	@echo "Testing prediction API..."
	@curl -X POST http://localhost:8080/predict \
		-H "Content-Type: application/json" \
		-d '{"data":[{"day_of_week":5,"month":12,"is_weekend":1,"is_holiday":0,"temperature":15.5,"precipitation":0.0,"humidity":65,"quantity_lag_1":10,"quantity_lag_7":12,"quantity_rolling_mean_7d":11.5,"quantity_rolling_std_7d":2.1,"price":99.99,"year":2024,"day":15,"day_of_year":349,"week_of_year":50,"is_month_start":0,"is_month_end":0,"quarter":4}]}'

drift: ## Run drift detection
	docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
		ingestion python -m src.monitoring.drift_check --days-back 7

health: ## Check health of all services
	@echo "Checking service health..."
	@echo -n "MinIO:     " && curl -sf http://localhost:9000/minio/health/live > /dev/null && echo "✓" || echo "✗"
	@echo -n "MLflow:    " && curl -sf http://localhost:5000/health > /dev/null && echo "✓" || echo "✗"
	@echo -n "Serving:   " && curl -sf http://localhost:8080/health > /dev/null && echo "✓" || echo "✗"
	@echo -n "Grafana:   " && curl -sf http://localhost:3000/api/health > /dev/null && echo "✓" || echo "✗"

build: ## Build all Docker images
	docker compose build

rebuild: ## Rebuild all Docker images (no cache)
	docker compose build --no-cache

clean: ## Clean Python cache files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".coverage" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleaned Python cache files"

ci: ## Run CI pipeline locally
	@echo "Running CI pipeline..."
	@$(MAKE) lint
	@$(MAKE) test
	@echo "✓ CI checks passed"

notebook: ## Start Jupyter notebook
	docker compose run --rm -p 8888:8888 \
		-e PYTHONPATH=/app \
		ingestion jupyter notebook --ip=0.0.0.0 --allow-root --no-browser
