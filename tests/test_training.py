"""Tests for model training."""

import pandas as pd
import pytest
import numpy as np
from sklearn.ensemble import RandomForestRegressor

from src.training.train import ModelTrainer


class TestModelTrainer:
    """Test model trainer."""

    def test_init(self):
        """Test initialization."""
        trainer = ModelTrainer()
        assert trainer is not None
        assert trainer.model_type in ["xgboost", "random_forest"]

    def test_prepare_data(self, sample_features):
        """Test data preparation."""
        trainer = ModelTrainer()
        df = sample_features.copy()

        X_train, X_test, y_train, y_test = trainer.prepare_data(df, target_col="quantity")

        assert len(X_train) > 0
        assert len(X_test) > 0
        assert len(y_train) == len(X_train)
        assert len(y_test) == len(X_test)

        # Check no target in features
        assert "quantity" not in X_train.columns
        assert "quantity" not in X_test.columns

    def test_train_model(self, sample_features):
        """Test model training."""
        trainer = ModelTrainer()
        df = sample_features.copy()

        X_train, X_test, y_train, y_test = trainer.prepare_data(df, target_col="quantity")

        # Train with Random Forest (faster for testing)
        model = trainer.train_model(
            X_train, y_train,
            model_type="random_forest",
            params={"n_estimators": 10, "random_state": 42}
        )

        assert model is not None
        assert isinstance(model, RandomForestRegressor)

        # Test prediction
        predictions = model.predict(X_test)
        assert len(predictions) == len(X_test)
        assert all(predictions >= 0)

    def test_evaluate_model(self, sample_features):
        """Test model evaluation."""
        trainer = ModelTrainer()
        df = sample_features.copy()

        X_train, X_test, y_train, y_test = trainer.prepare_data(df, target_col="quantity")

        model = trainer.train_model(
            X_train, y_train,
            model_type="random_forest",
            params={"n_estimators": 10, "random_state": 42}
        )

        metrics = trainer.evaluate_model(model, X_test, y_test)

        assert "mae" in metrics
        assert "rmse" in metrics
        assert "r2" in metrics

        assert metrics["mae"] >= 0
        assert metrics["rmse"] >= 0
        assert -1 <= metrics["r2"] <= 1
