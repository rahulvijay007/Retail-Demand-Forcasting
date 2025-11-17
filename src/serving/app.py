"""FastAPI application for model serving."""

import time
from typing import Dict, List

import mlflow
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, generate_latest
from pydantic import BaseModel, Field
from starlette.responses import Response

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger(__name__)

# Prometheus metrics
PREDICTION_COUNT = Counter(
    "prediction_requests_total",
    "Total prediction requests"
)
PREDICTION_LATENCY = Histogram(
    "prediction_latency_seconds",
    "Prediction latency in seconds"
)
PREDICTION_ERRORS = Counter(
    "prediction_errors_total",
    "Total prediction errors"
)


class PredictionInput(BaseModel):
    """Input schema for predictions."""

    data: List[Dict] = Field(..., description="List of feature dictionaries")

    class Config:
        schema_extra = {
            "example": {
                "data": [
                    {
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
                        "price": 49.99
                    }
                ]
            }
        }


class PredictionOutput(BaseModel):
    """Output schema for predictions."""

    predictions: List[float] = Field(..., description="Predicted values")
    model_version: str = Field(..., description="Model version used")
    prediction_time_ms: float = Field(..., description="Prediction time in milliseconds")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    model_loaded: bool
    model_uri: str


class ModelServer:
    """Model server that loads and serves predictions."""

    def __init__(self):
        """Initialize model server."""
        self.config = get_config()
        self.model = None
        self.model_uri = self.config.model_uri
        self.model_version = "unknown"

        # Set MLflow tracking URI
        mlflow.set_tracking_uri(self.config.mlflow_tracking_uri)

        self.load_model()

    def load_model(self) -> None:
        """Load model from MLflow."""
        try:
            logger.info(f"Loading model from {self.model_uri}")

            self.model = mlflow.pyfunc.load_model(self.model_uri)

            # Extract version info
            if "Production" in self.model_uri:
                self.model_version = "Production"
            elif "Staging" in self.model_uri:
                self.model_version = "Staging"

            logger.info(f"Model loaded successfully (version: {self.model_version})")

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def predict(self, input_data: List[Dict]) -> List[float]:
        """
        Make predictions.

        Args:
            input_data: List of feature dictionaries

        Returns:
            List of predictions
        """
        if self.model is None:
            raise RuntimeError("Model not loaded")

        try:
            # Convert to DataFrame
            df = pd.DataFrame(input_data)

            # Make predictions
            predictions = self.model.predict(df)

            # Convert to list
            if isinstance(predictions, np.ndarray):
                predictions = predictions.tolist()

            return predictions

        except Exception as e:
            logger.error(f"Prediction error: {e}")
            raise


def create_app() -> FastAPI:
    """
    Create FastAPI application.

    Returns:
        FastAPI app instance
    """
    app = FastAPI(
        title="Retail Demand Forecasting API",
        description="Model serving API for retail demand forecasting",
        version="1.0.0"
    )

    # Initialize model server
    model_server = ModelServer()

    @app.get("/", response_model=Dict[str, str])
    async def root():
        """Root endpoint."""
        return {
            "message": "Retail Demand Forecasting API",
            "version": "1.0.0",
            "endpoints": ["/predict", "/health", "/metrics"]
        }

    @app.get("/health", response_model=HealthResponse)
    async def health():
        """Health check endpoint."""
        return HealthResponse(
            status="healthy" if model_server.model is not None else "unhealthy",
            model_loaded=model_server.model is not None,
            model_uri=model_server.model_uri
        )

    @app.post("/predict", response_model=PredictionOutput)
    async def predict(input: PredictionInput):
        """
        Prediction endpoint.

        Args:
            input: Prediction input

        Returns:
            Prediction output
        """
        PREDICTION_COUNT.inc()

        start_time = time.time()

        try:
            predictions = model_server.predict(input.data)

            latency = time.time() - start_time
            PREDICTION_LATENCY.observe(latency)

            return PredictionOutput(
                predictions=predictions,
                model_version=model_server.model_version,
                prediction_time_ms=latency * 1000
            )

        except Exception as e:
            PREDICTION_ERRORS.inc()
            logger.error(f"Prediction failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint."""
        return Response(
            content=generate_latest(),
            media_type="text/plain"
        )

    return app


def main():
    """CLI entry point for model server."""
    import uvicorn

    config = get_config()

    app = create_app()

    uvicorn.run(
        app,
        host=config.model_server_host,
        port=config.model_server_port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
