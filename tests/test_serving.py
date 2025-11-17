"""Tests for model serving API."""

import pytest
from fastapi.testclient import TestClient

# Note: This test requires a model to be registered in MLflow
# For CI/CD, we'll mock the model loading


class TestServingAPI:
    """Test serving API endpoints."""

    def test_api_creation(self):
        """Test API creation (without model loading)."""
        # This would require mocking MLflow model loading
        # For now, just test imports
        from src.serving.app import create_app

        # In a real test, we'd mock ModelServer.load_model
        # and then test the endpoints
        assert create_app is not None

    def test_prediction_input_schema(self):
        """Test prediction input schema."""
        from src.serving.app import PredictionInput

        # Valid input
        valid_input = {
            "data": [
                {
                    "day_of_week": 5,
                    "month": 12,
                    "is_weekend": 1,
                    "temperature": 15.5,
                    "quantity_lag_1": 10
                }
            ]
        }

        input_obj = PredictionInput(**valid_input)
        assert len(input_obj.data) == 1
        assert input_obj.data[0]["day_of_week"] == 5

    # Additional endpoint tests would go here
    # They would require mocking the MLflow model loading
