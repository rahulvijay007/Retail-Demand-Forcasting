# Kubernetes Deployment

This directory contains Kubernetes manifests for deploying the Retail Demand Forecasting pipeline.

## Prerequisites

- Kubernetes cluster (v1.24+)
- kubectl configured
- Helm 3.x (optional, for dependencies)
- Container registry access (GHCR, DocR, ECR, etc.)

## Quick Start

1. **Create namespace:**
   ```bash
   kubectl apply -f namespace.yaml
   ```

2. **Create secrets:**
   ```bash
   kubectl create secret generic retail-secrets \
     --namespace=retail-demand-forecasting \
     --from-literal=MINIO_ROOT_USER=minioadmin \
     --from-literal=MINIO_ROOT_PASSWORD=minioadmin \
     --from-literal=AWS_ACCESS_KEY_ID=your-key \
     --from-literal=AWS_SECRET_ACCESS_KEY=your-secret
   ```

3. **Apply configurations:**
   ```bash
   kubectl apply -f configmap.yaml
   ```

4. **Deploy services:**
   ```bash
   kubectl apply -f serving-deployment.yaml
   kubectl apply -f simulator-deployment.yaml
   ```

## Infrastructure Components

### External Dependencies

Deploy these using Helm or managed services:

```bash
# MinIO (S3-compatible storage)
helm repo add minio https://charts.min.io/
helm install minio minio/minio \
  --namespace retail-demand-forecasting \
  --set rootUser=minioadmin \
  --set rootPassword=minioadmin

# Kafka
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install kafka bitnami/kafka \
  --namespace retail-demand-forecasting

# PostgreSQL
helm install postgres bitnami/postgresql \
  --namespace retail-demand-forecasting \
  --set auth.username=mlflow \
  --set auth.password=mlflow \
  --set auth.database=mlflow

# MLflow (custom deployment)
kubectl apply -f mlflow-deployment.yaml
```

## Canary Deployment (Optional)

For canary rollouts with Istio:

```bash
kubectl apply -f canary/
```

This will create:
- VirtualService for traffic splitting
- DestinationRule for version subsets
- 90/10 traffic split between stable and canary

## Monitoring

Access metrics:

```bash
kubectl port-forward -n retail-demand-forecasting svc/model-serving 8080:80
curl http://localhost:8080/metrics
```

## Scaling

```bash
# Auto-scale serving
kubectl autoscale deployment model-serving \
  --namespace=retail-demand-forecasting \
  --cpu-percent=70 \
  --min=2 \
  --max=10
```

## Troubleshooting

```bash
# Check pod status
kubectl get pods -n retail-demand-forecasting

# View logs
kubectl logs -n retail-demand-forecasting -l app=model-serving --tail=100

# Describe deployment
kubectl describe deployment model-serving -n retail-demand-forecasting
```
