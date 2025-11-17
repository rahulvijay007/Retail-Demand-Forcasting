# Project Manifest - Retail Demand Forecasting

## 📋 Complete File Listing

This document provides a comprehensive overview of all files in the project and their purposes.

## 🏗️ Core Source Code (`src/`)

### Utilities (`src/utils/`)
- `__init__.py` - Package initialization
- `config.py` - Configuration management using Pydantic settings
- `logger.py` - Centralized logging setup
- `storage.py` - S3/MinIO storage abstraction layer

### Data Simulation (`src/simulator/`)
- `__init__.py` - Package initialization
- `pos_producer.py` - POS event generator with Kafka/S3 support
- `weather_fetcher.py` - Weather & holiday data fetcher with mock mode

### Data Ingestion (`src/ingestion/`)
- `__init__.py` - Package initialization
- `ingest.py` - Kafka consumer and parquet aggregation service

### Feature Engineering (`src/features/`)
- `__init__.py` - Package initialization
- `build_features.py` - Feature pipeline with rolling windows, lags, and external data

### Model Training (`src/training/`)
- `__init__.py` - Package initialization
- `train.py` - Model training with MLflow tracking
- `validate.py` - Model validation and auto-promotion logic

### Model Serving (`src/serving/`)
- `__init__.py` - Package initialization
- `app.py` - FastAPI application with Prometheus metrics

### Monitoring (`src/monitoring/`)
- `__init__.py` - Package initialization
- `drift_check.py` - Data drift detection using Evidently/statistical methods

## 🧪 Tests (`tests/`)

- `__init__.py` - Test package initialization
- `conftest.py` - Pytest fixtures and configuration
- `test_simulator.py` - Unit tests for POS simulator and weather fetcher
- `test_features.py` - Unit tests for feature engineering
- `test_training.py` - Unit tests for model training
- `test_serving.py` - Unit tests for serving API
- `test_integration.py` - Integration tests for complete pipeline

## 🐳 Docker Configuration

### Dockerfiles (`docker/`)
- `Dockerfile.mlflow` - MLflow tracking server image
- `Dockerfile.simulator` - POS data simulator image
- `Dockerfile.ingestion` - Data ingestion service image
- `Dockerfile.serving` - Model serving API image
- `Dockerfile.training` - Training job image
- `prometheus.yml` - Prometheus scrape configuration

### Grafana Configuration (`docker/grafana/`)
- `datasources/prometheus.yml` - Prometheus datasource configuration
- `dashboards/dashboard.yml` - Dashboard provisioning configuration

### Main Compose File
- `docker-compose.yml` - Complete local stack definition

## ☸️ Kubernetes Manifests (`k8s/`)

- `namespace.yaml` - Kubernetes namespace definition
- `configmap.yaml` - Application configuration
- `serving-deployment.yaml` - Model serving deployment, service, and ingress
- `simulator-deployment.yaml` - POS simulator deployment
- `README.md` - Kubernetes deployment guide

## 🔄 CI/CD (`.github/workflows/`)

- `ci-cd.yml` - GitHub Actions workflow for testing, building, and deployment

## 📅 Airflow DAGs (`airflow/dags/`)

- `__init__.py` - DAG package initialization
- `daily_ingestion_dag.py` - Hourly ingestion and feature building
- `training_dag.py` - Daily training, validation, and promotion
- `weather_fetch_dag.py` - Periodic weather data fetching

## 📓 Notebooks (`notebooks/`)

- `demo.ipynb` - Interactive demo notebook with visualizations

## 🛠️ Scripts (`scripts/`)

- `setup.sh` - Linux/Mac setup script
- `quick-demo.sh` - Linux/Mac automated demo
- `quick-demo.bat` - Windows automated demo

## 📄 Configuration Files

### Python Environment
- `requirements.txt` - Python dependencies
- `pyproject.toml` - Black, isort, pytest configuration

### Application Configuration
- `config.yaml` - Stores, SKUs, features, and model configuration
- `.env.example` - Environment variable template
- `.gitignore` - Git ignore patterns
- `.dockerignore` - Docker ignore patterns

### Build Tools
- `Makefile` - Convenience commands for development

## 📚 Documentation

- `README.md` - Comprehensive project documentation
- `DELIVERABLE_SUMMARY.md` - Quick reference and demo guide
- `QUICKSTART.md` - 5-minute getting started guide
- `PROJECT_MANIFEST.md` - This file
- `LICENSE` - MIT License

## 📊 File Statistics

### By Type

| Type | Count | Purpose |
|------|-------|---------|
| Python Source | 13 | Core application logic |
| Python Tests | 6 | Test coverage |
| Dockerfiles | 5 | Container definitions |
| K8s Manifests | 4 | Kubernetes deployment |
| Airflow DAGs | 3 | Workflow orchestration |
| Configuration | 8 | App and environment config |
| Documentation | 5 | Guides and references |
| Scripts | 3 | Automation helpers |

### Lines of Code (Approximate)

| Category | Lines |
|----------|-------|
| Source Code | ~2,500 |
| Tests | ~800 |
| Configuration | ~600 |
| Documentation | ~1,500 |
| **Total** | **~5,400** |

## 🎯 Key Components by Feature

### Must-Have Features

| Feature | Files | Status |
|---------|-------|--------|
| Automated Data Collection | `pos_producer.py`, `weather_fetcher.py` | ✅ |
| Ingestion & Storage | `ingest.py`, `storage.py` | ✅ |
| Feature Engineering | `build_features.py` | ✅ |
| Training & Tracking | `train.py`, `validate.py` | ✅ |
| Model Serving | `app.py` | ✅ |
| CI/CD | `ci-cd.yml` | ✅ |
| Monitoring | `drift_check.py`, Prometheus/Grafana configs | ✅ |
| Automated Retrain | Airflow DAGs | ✅ |
| Docker Compose | `docker-compose.yml` | ✅ |
| Documentation | All .md files | ✅ |

### Extra Credit Features

| Feature | Files | Status |
|---------|-------|--------|
| Kubernetes Manifests | `k8s/*.yaml` | ✅ |
| Evidently Integration | `drift_check.py` | ✅ |
| Comprehensive Tests | `tests/*.py` | ✅ |
| Demo Notebook | `demo.ipynb` | ✅ |
| Automation Scripts | `scripts/*.sh`, `Makefile` | ✅ |

## 🔍 Navigation Guide

### I want to...

**...understand the architecture**
→ Start with `README.md` Architecture section

**...run the demo quickly**
→ Use `QUICKSTART.md` or `scripts/quick-demo.sh`

**...modify data generation**
→ Edit `src/simulator/pos_producer.py` and `config.yaml`

**...change features**
→ Edit `src/features/build_features.py` and `config.yaml` features section

**...adjust model parameters**
→ Edit `config.yaml` model section

**...add new tests**
→ Add to `tests/` following existing patterns in `conftest.py`

**...deploy to Kubernetes**
→ Follow `k8s/README.md`

**...customize CI/CD**
→ Edit `.github/workflows/ci-cd.yml`

**...add monitoring dashboards**
→ Add to `docker/grafana/dashboards/`

**...schedule new jobs**
→ Add DAG to `airflow/dags/`

## 🚀 Entry Points

### CLI Commands

All Python modules can be run as scripts:

```bash
# Simulator
python -m src.simulator.pos_producer --help
python -m src.simulator.weather_fetcher --help

# Ingestion
python -m src.ingestion.ingest --help

# Features
python -m src.features.build_features --help

# Training
python -m src.training.train --help
python -m src.training.validate --help

# Serving
python -m src.serving.app

# Monitoring
python -m src.monitoring.drift_check --help
```

### Docker Commands

```bash
# Build all images
docker compose build

# Start services
docker compose up -d

# Run one-off commands
docker compose run --rm <service> <command>

# View logs
docker compose logs -f <service>
```

### Make Commands

```bash
make help           # Show all commands
make start          # Start services
make demo           # Run complete demo
make test           # Run tests
make lint           # Run linters
```

## 📝 File Naming Conventions

- `*.py` - Python source code
- `test_*.py` - Test files
- `Dockerfile.*` - Service-specific Dockerfiles
- `*.yaml` / `*.yml` - Configuration and manifests
- `*.md` - Markdown documentation
- `*.sh` - Shell scripts (Linux/Mac)
- `*.bat` - Batch scripts (Windows)

## 🔄 Update History

This manifest reflects the complete project as delivered. All components are implemented and tested.

**Last Updated**: 2024-01-17
**Version**: 1.0.0
**Status**: Production Ready ✅

---

**For questions or issues, refer to the main README.md or open an issue on GitHub.**
