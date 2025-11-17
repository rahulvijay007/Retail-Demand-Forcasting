# Retail Demand Forecasting - MLOps Pipeline

[![CI/CD](https://github.com/your-org/retail-demand-forecasting/workflows/CI/CD%20Pipeline/badge.svg)](https://github.com/your-org/retail-demand-forecasting/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)

A production-ready, fully automated MLOps pipeline for retail demand forecasting with continuous data generation, model training, drift detection, and serving.

## 🎯 Key Features

- **Automated Data Collection**: Continuous POS event simulation with Kafka/MinIO
- **Complete ML Pipeline**: Feature engineering, training, validation, and auto-promotion
- **MLflow Integration**: Experiment tracking and model registry
- **Production Serving**: FastAPI with Prometheus metrics
- **Drift Detection**: Automated monitoring with Evidently
- **CI/CD**: GitHub Actions for testing, building, and deployment
- **Observability**: Prometheus + Grafana dashboards
- **Local-First**: One-command Docker Compose setup
- **Cloud-Ready**: Kubernetes manifests included

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- 8GB RAM minimum
- 20GB disk space

### One-Command Demo

```bash
# Clone the repository
git clone https://github.com/your-org/retail-demand-forecasting.git
cd retail-demand-forecasting

# Copy environment configuration
cp .env.example .env

# Start the entire stack
docker compose up --build
```

That's it! The stack will:
1. Start MinIO, Kafka, PostgreSQL, MLflow, Prometheus, and Grafana
2. Begin simulating POS sales events
3. Automatically ingest and aggregate data
4. Be ready for training and serving

### Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| MLflow UI | http://localhost:5000 | - |
| Grafana | http://localhost:3000 | admin/admin |
| Prometheus | http://localhost:9090 | - |
| MinIO Console | http://localhost:9001 | minioadmin/minioadmin |
| Model API | http://localhost:8080/docs | - |

## 📊 Demo Workflow

### 1. Generate Historical Data

```bash
# Generate 30 days of synthetic sales data
docker compose run --rm simulator python -m src.simulator.pos_producer \
  --mode historical \
  --start-date 2024-01-01 \
  --end-date 2024-01-30 \
  --events-per-day 1000
```

### 2. Ingest and Process Data

```bash
# Run backfill ingestion
docker compose run --rm ingestion python -m src.ingestion.ingest \
  --mode backfill \
  --start-date 2024-01-01 \
  --end-date 2024-01-30
```

### 3. Build Features

```bash
# Generate feature dataset
docker compose run --rm -e PYTHONPATH=/app ingestion \
  python -m src.features.build_features \
  --start-date 2024-01-01 \
  --end-date 2024-01-30
```

### 4. Train Model

```bash
# Train and register model in MLflow
docker compose run --rm -e PYTHONPATH=/app \
  -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  ingestion python -m src.training.train \
  --feature-file train.parquet \
  --run-name initial_training
```

### 5. Test Predictions

```bash
# Test the serving API
curl -X POST http://localhost:8080/predict \
  -H "Content-Type: application/json" \
  -d '{
    "data": [{
      "day_of_week": 5,
      "month": 12,
      "is_weekend": 1,
      "is_holiday": 0,
      "temperature": 15.5,
      "precipitation": 0.0,
      "humidity": 65,
      "quantity_lag_1": 10,
      "quantity_lag_7": 12,
      "quantity_rolling_mean_7d": 11.5,
      "quantity_rolling_std_7d": 2.1,
      "price": 99.99,
      "year": 2024,
      "day": 15,
      "day_of_year": 349,
      "week_of_year": 50,
      "is_month_start": 0,
      "is_month_end": 0,
      "quarter": 4
    }]
  }'
```

### 6. Check Drift

```bash
# Run drift detection
docker compose run --rm -e PYTHONPATH=/app \
  -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  ingestion python -m src.monitoring.drift_check \
  --days-back 7 \
  --threshold 0.1
```

## 🏗️ Architecture

```
┌─────────────┐      ┌──────────┐      ┌────────────┐
│ POS         │─────▶│  Kafka   │─────▶│ Ingestion  │
│ Simulator   │      │          │      │  Service   │
└─────────────┘      └──────────┘      └────────────┘
                                              │
                                              ▼
                    ┌──────────────────────────────────┐
                    │         MinIO / S3               │
                    │  raw/  aggregated/  features/    │
                    └──────────────────────────────────┘
                                              │
                    ┌─────────────────────────┴──────┐
                    ▼                                ▼
            ┌────────────────┐           ┌─────────────────┐
            │ Feature        │           │  Training       │
            │ Engineering    │           │  Pipeline       │
            └────────────────┘           └─────────────────┘
                                                  │
                                                  ▼
                                         ┌──────────────────┐
                                         │   MLflow         │
                                         │   Registry       │
                                         └──────────────────┘
                                                  │
                                                  ▼
                                         ┌──────────────────┐
                                         │  Model Serving   │
                                         │  (FastAPI)       │
                                         └──────────────────┘
                                                  │
                                                  ▼
                                         ┌──────────────────┐
                                         │  Prometheus +    │
                                         │  Grafana         │
                                         └──────────────────┘
```

## 📁 Project Structure

```
retail-demand-forecasting/
├── src/
│   ├── simulator/          # Data generation
│   │   ├── pos_producer.py
│   │   └── weather_fetcher.py
│   ├── ingestion/          # Data ingestion
│   │   └── ingest.py
│   ├── features/           # Feature engineering
│   │   └── build_features.py
│   ├── training/           # Model training
│   │   ├── train.py
│   │   └── validate.py
│   ├── serving/            # Model serving
│   │   └── app.py
│   ├── monitoring/         # Drift detection
│   │   └── drift_check.py
│   └── utils/              # Shared utilities
│       ├── config.py
│       ├── logger.py
│       └── storage.py
├── tests/                  # Unit & integration tests
├── airflow/               # Airflow DAGs
│   └── dags/
├── docker/                # Dockerfiles & configs
├── k8s/                   # Kubernetes manifests
├── notebooks/             # Demo notebooks
├── .github/workflows/     # CI/CD pipelines
├── docker-compose.yml     # Local stack
├── requirements.txt       # Python dependencies
├── config.yaml           # Application config
└── README.md
```

## 🧪 Testing

### Run Unit Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_features.py -v
```

### Run Integration Tests

```bash
# Start required services
docker compose up -d minio postgres kafka mlflow

# Run integration tests
pytest tests/test_integration.py -v

# Cleanup
docker compose down -v
```

### Run Linters

```bash
# Black formatting
black src/ tests/

# Flake8 linting
flake8 src/ --max-line-length=100

# isort import sorting
isort src/ tests/
```

## 🔄 CI/CD

The project includes a complete GitHub Actions workflow that:

1. **Runs tests** on every push/PR
2. **Lints code** with flake8, black, isort
3. **Builds Docker images** and pushes to GHCR
4. **Runs integration tests** with Docker Compose
5. **Scans for vulnerabilities** with Trivy
6. **Deploys** to staging/production (when configured)

See `.github/workflows/ci-cd.yml` for details.

## 🚢 Deployment

### Docker Compose (Local/Staging)

```bash
# Production mode
docker compose -f docker-compose.yml up -d

# Scale serving instances
docker compose up -d --scale serving=3
```

### Kubernetes (Production)

```bash
# Create namespace and secrets
kubectl apply -f k8s/namespace.yaml

kubectl create secret generic retail-secrets \
  --namespace=retail-demand-forecasting \
  --from-literal=MINIO_ROOT_USER=your-user \
  --from-literal=MINIO_ROOT_PASSWORD=your-password

# Deploy services
kubectl apply -f k8s/

# Check status
kubectl get pods -n retail-demand-forecasting

# Access API
kubectl port-forward -n retail-demand-forecasting svc/model-serving 8080:80
```

See `k8s/README.md` for detailed Kubernetes deployment instructions.

## 📈 Monitoring & Observability

### Grafana Dashboards

1. Open http://localhost:3000
2. Login with admin/admin
3. Navigate to Dashboards
4. View model serving metrics:
   - Request rate
   - Latency percentiles
   - Error rate
   - Prediction distribution

### Prometheus Metrics

The serving API exposes metrics at `/metrics`:

- `prediction_requests_total` - Total prediction requests
- `prediction_latency_seconds` - Prediction latency histogram
- `prediction_errors_total` - Total prediction errors

### MLflow Tracking

View experiment runs and model versions:
- http://localhost:5000
- Compare metrics across runs
- Download artifacts
- Manage model lifecycle (Staging → Production)

## 🔧 Configuration

### Environment Variables

Key configuration options in `.env`:

```bash
# Mode
LOCAL=true                          # Local or cloud mode

# MinIO/S3
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
MINIO_ENDPOINT=minio:9000

# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092

# MLflow
MLFLOW_TRACKING_URI=http://mlflow:5000
MODEL_NAME=RetailDemand
MODEL_URI=models:/RetailDemand/Production

# Simulator
SIMULATOR_RATE=1.0                  # Events per second
NUM_STORES=10
NUM_SKUS=50

# Training
AUTO_PROMOTE=true                   # Auto-promote better models
METRIC_THRESHOLD=0.9               # MAE threshold

# Monitoring
DRIFT_THRESHOLD=0.1                 # Drift detection threshold
```

### Application Configuration

Edit `config.yaml` to customize:

- Store locations and configurations
- SKU catalog
- Feature engineering parameters
- Model hyperparameters
- Monitoring settings

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Run tests (`pytest tests/`)
4. Run linters (`black src/ && flake8 src/`)
5. Commit changes (`git commit -m 'Add amazing feature'`)
6. Push to branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with MLflow, FastAPI, XGBoost, and Evidently
- Inspired by production ML systems at scale
- Docker Compose for local-first development

## 📞 Support

- Documentation: See `DELIVERABLE_SUMMARY.md` for quick reference
- Issues: [GitHub Issues](https://github.com/your-org/retail-demand-forecasting/issues)
- Demo: Run `notebooks/demo.ipynb` for interactive walkthrough

## 🎓 Learning Resources

- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Evidently Documentation](https://docs.evidentlyai.com/)
- [XGBoost Documentation](https://xgboost.readthedocs.io/)

---

**Made with ❤️ for MLOps practitioners**
