#!/bin/bash
# Setup script for Retail Demand Forecasting project

set -e

echo "========================================="
echo "Retail Demand Forecasting - Setup"
echo "========================================="
echo ""

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker."
    exit 1
fi
echo "✓ Docker found"

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose not found. Please install Docker Compose."
    exit 1
fi
echo "✓ Docker Compose found"

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ .env file created"
else
    echo "✓ .env file already exists"
fi

# Create data directories
echo ""
echo "Creating data directories..."
mkdir -p data/{raw,aggregated,features,models}
echo "✓ Data directories created"

# Pull base images
echo ""
echo "Pulling Docker base images..."
docker pull python:3.11-slim
docker pull confluentinc/cp-kafka:7.5.0
docker pull confluentinc/cp-zookeeper:7.5.0
docker pull minio/minio:latest
docker pull postgres:15-alpine
docker pull prom/prometheus:latest
docker pull grafana/grafana:latest
echo "✓ Base images pulled"

echo ""
echo "========================================="
echo "✓ Setup complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Review and customize .env file:"
echo "   nano .env"
echo ""
echo "2. Start the services:"
echo "   docker compose up -d"
echo "   OR"
echo "   make start"
echo ""
echo "3. Run the demo:"
echo "   make demo"
echo ""
echo "4. Access services:"
echo "   - MLflow:  http://localhost:5000"
echo "   - Grafana: http://localhost:3000 (admin/admin)"
echo "   - MinIO:   http://localhost:9001 (minioadmin/minioadmin)"
echo "   - API:     http://localhost:8080/docs"
echo ""
echo "For more information, see README.md and DELIVERABLE_SUMMARY.md"
echo ""
