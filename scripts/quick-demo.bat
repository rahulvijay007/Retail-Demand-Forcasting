@echo off
REM Quick demo script for Windows - runs complete pipeline

echo =========================================
echo Retail Demand Forecasting - Quick Demo
echo =========================================
echo.

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop.
    pause
    exit /b 1
)

echo Checking if services are running...
docker compose ps | findstr "Up" >nul 2>&1
if errorlevel 1 (
    echo Starting services...
    docker compose up -d
    echo Waiting for services to be ready...
    timeout /t 30 /nobreak >nul
) else (
    echo Services already running
)

echo.
echo Step 1: Generating historical data...
docker compose run --rm simulator python -m src.simulator.pos_producer --mode historical --start-date 2024-01-01 --end-date 2024-01-30 --events-per-day 500

echo.
echo Step 2: Fetching weather data...
docker compose run --rm -e PYTHONPATH=/app ingestion python -m src.simulator.weather_fetcher --days 90

echo.
echo Step 3: Ingesting and aggregating data...
docker compose run --rm ingestion python -m src.ingestion.ingest --mode backfill --start-date 2024-01-01 --end-date 2024-01-30

echo.
echo Step 4: Building features...
docker compose run --rm -e PYTHONPATH=/app ingestion python -m src.features.build_features --start-date 2024-01-01 --end-date 2024-01-30

echo.
echo Step 5: Training model...
docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 ingestion python -m src.training.train --run-name quick_demo

echo.
echo Step 6: Testing prediction API...
echo Note: You may need to promote the model first via MLflow UI
curl -X POST http://localhost:8080/predict -H "Content-Type: application/json" -d "{\"data\":[{\"day_of_week\":5,\"month\":12,\"is_weekend\":1,\"is_holiday\":0,\"temperature\":15.5,\"precipitation\":0.0,\"humidity\":65,\"quantity_lag_1\":10,\"quantity_lag_7\":12,\"quantity_rolling_mean_7d\":11.5,\"quantity_rolling_std_7d\":2.1,\"price\":99.99,\"year\":2024,\"day\":15,\"day_of_year\":349,\"week_of_year\":50,\"is_month_start\":0,\"is_month_end\":0,\"quarter\":4}]}"

echo.
echo Step 7: Running drift detection...
docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 ingestion python -m src.monitoring.drift_check --days-back 7

echo.
echo =========================================
echo Demo Complete!
echo =========================================
echo.
echo Access the following services:
echo.
echo   MLflow UI:       http://localhost:5000
echo   Grafana:         http://localhost:3000 (admin/admin)
echo   MinIO Console:   http://localhost:9001 (minioadmin/minioadmin)
echo   API Docs:        http://localhost:8080/docs
echo   Prometheus:      http://localhost:9090
echo.
echo View logs:
echo   docker compose logs -f
echo.
echo Stop services:
echo   docker compose down
echo.
pause
