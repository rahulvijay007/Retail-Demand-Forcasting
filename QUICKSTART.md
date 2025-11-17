# Quick Start Guide

## 🚀 5-Minute Setup

### Step 1: Prerequisites Check

Ensure you have:
- ✅ Docker Desktop installed and running
- ✅ At least 8GB RAM available
- ✅ 20GB free disk space

### Step 2: Clone & Setup

```bash
# Clone repository
git clone https://github.com/your-org/retail-demand-forecasting.git
cd retail-demand-forecasting

# Copy environment file
cp .env.example .env
```

### Step 3: Start Services

**Option A - Docker Compose (Simple):**
```bash
docker compose up -d
```

**Option B - Make (Linux/Mac):**
```bash
make start
```

Wait 30 seconds for services to initialize.

### Step 4: Run Demo

**Linux/Mac:**
```bash
chmod +x scripts/quick-demo.sh
./scripts/quick-demo.sh
```

**Windows:**
```bash
scripts\quick-demo.bat
```

**Or manually with Make:**
```bash
make demo
```

### Step 5: Explore

Open in your browser:

| Service | URL | Credentials |
|---------|-----|-------------|
| 🎯 **Model API** | http://localhost:8080/docs | - |
| 📊 **MLflow** | http://localhost:5000 | - |
| 📈 **Grafana** | http://localhost:3000 | admin/admin |
| 💾 **MinIO** | http://localhost:9001 | minioadmin/minioadmin |

## 🧪 Test the API

```bash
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

Expected response:
```json
{
  "predictions": [12.5],
  "model_version": "Production",
  "prediction_time_ms": 15.2
}
```

## 📚 Next Steps

1. **Explore MLflow**: View experiments and models at http://localhost:5000
2. **Check Grafana**: See metrics at http://localhost:3000
3. **Run Notebook**: `jupyter notebook notebooks/demo.ipynb`
4. **Read Docs**: See `README.md` and `DELIVERABLE_SUMMARY.md`

## 🛠️ Common Commands

```bash
# View logs
docker compose logs -f

# Stop services
docker compose down

# Destroy everything
docker compose down -v

# Run tests
pytest tests/ -v

# Retrain model
make train

# Check drift
make drift
```

## ❓ Troubleshooting

**Services won't start?**
```bash
docker compose down -v
docker compose up --build
```

**API returns 500 error?**
- Check if model is promoted to Production in MLflow UI
- Restart serving: `docker compose restart serving`

**No data in MinIO?**
- Run simulator: `make demo-data`
- Check logs: `docker compose logs simulator`

## 📖 Full Documentation

For complete documentation, see:
- [README.md](README.md) - Comprehensive guide
- [DELIVERABLE_SUMMARY.md](DELIVERABLE_SUMMARY.md) - What's included
- [k8s/README.md](k8s/README.md) - Kubernetes deployment

## 🎉 You're Ready!

The pipeline is now running with:
- ✅ Continuous data generation
- ✅ Automated ingestion
- ✅ Model training capability
- ✅ Production serving
- ✅ Monitoring & drift detection

Happy forecasting! 🚀
