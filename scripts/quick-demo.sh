#!/bin/bash
# Quick demo script - runs complete pipeline

set -e

echo "========================================="
echo "Retail Demand Forecasting - Quick Demo"
echo "========================================="
echo ""

# Check if services are running
echo "Checking if services are running..."
if ! docker compose ps | grep -q "Up"; then
    echo "Starting services..."
    docker compose up -d
    echo "Waiting for services to be ready..."
    sleep 30
else
    echo "✓ Services already running"
fi

echo ""
echo "Step 1: Generating historical data..."
docker compose run --rm simulator python -m src.simulator.pos_producer \
    --mode historical \
    --start-date 2024-01-01 \
    --end-date 2024-01-30 \
    --events-per-day 500

echo ""
echo "Step 2: Fetching weather data..."
docker compose run --rm -e PYTHONPATH=/app ingestion \
    python -m src.simulator.weather_fetcher --days 90

echo ""
echo "Step 3: Ingesting and aggregating data..."
docker compose run --rm ingestion python -m src.ingestion.ingest \
    --mode backfill \
    --start-date 2024-01-01 \
    --end-date 2024-01-30

echo ""
echo "Step 4: Building features..."
docker compose run --rm -e PYTHONPATH=/app ingestion \
    python -m src.features.build_features \
    --start-date 2024-01-01 \
    --end-date 2024-01-30

echo ""
echo "Step 5: Training model..."
RUN_OUTPUT=$(docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
    ingestion python -m src.training.train --run-name quick_demo_$(date +%Y%m%d_%H%M%S) 2>&1)

echo "$RUN_OUTPUT"

# Extract run ID from output
RUN_ID=$(echo "$RUN_OUTPUT" | grep -oP 'Run ID: \K[a-f0-9]+' | head -1)

if [ -n "$RUN_ID" ]; then
    echo ""
    echo "Step 6: Promoting model to production..."
    docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
        ingestion python -m src.training.validate --run-id $RUN_ID --auto-promote

    echo ""
    echo "Waiting for serving to reload model..."
    sleep 5

    echo ""
    echo "Step 7: Testing prediction API..."
    RESPONSE=$(curl -s -X POST http://localhost:8080/predict \
        -H "Content-Type: application/json" \
        -d '{
            "data": [{
                "day_of_week": 5, "month": 12, "is_weekend": 1, "is_holiday": 0,
                "temperature": 15.5, "precipitation": 0.0, "humidity": 65,
                "quantity_lag_1": 10, "quantity_lag_7": 12,
                "quantity_rolling_mean_7d": 11.5, "quantity_rolling_std_7d": 2.1,
                "price": 99.99, "year": 2024, "day": 15, "day_of_year": 349,
                "week_of_year": 50, "is_month_start": 0, "is_month_end": 0, "quarter": 4
            }]
        }')

    echo "Prediction response:"
    echo "$RESPONSE" | python -m json.tool || echo "$RESPONSE"
else
    echo "Warning: Could not extract run ID. Skipping promotion."
fi

echo ""
echo "Step 8: Running drift detection..."
docker compose run --rm -e PYTHONPATH=/app -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
    ingestion python -m src.monitoring.drift_check --days-back 7

echo ""
echo "========================================="
echo "✓ Demo Complete!"
echo "========================================="
echo ""
echo "Access the following services:"
echo ""
echo "  MLflow UI:       http://localhost:5000"
echo "  Grafana:         http://localhost:3000 (admin/admin)"
echo "  MinIO Console:   http://localhost:9001 (minioadmin/minioadmin)"
echo "  API Docs:        http://localhost:8080/docs"
echo "  Prometheus:      http://localhost:9090"
echo ""
echo "View logs:"
echo "  docker compose logs -f"
echo ""
echo "Stop services:"
echo "  docker compose down"
echo ""
