"""Model training with MLflow tracking."""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import mlflow
import mlflow.sklearn
import mlflow.xgboost
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
import xgboost as xgb

from ..utils.config import get_config, load_yaml_config
from ..utils.logger import get_logger
from ..utils.storage import S3StorageClient

logger = get_logger(__name__)


class ModelTrainer:
    """Trains demand forecasting model with MLflow tracking."""

    def __init__(self):
        """Initialize model trainer."""
        self.config = get_config()
        self.yaml_config = load_yaml_config()
        self.s3_client = S3StorageClient()

        # Set MLflow tracking URI
        mlflow.set_tracking_uri(self.config.mlflow_tracking_uri)
        mlflow.set_experiment("retail-demand-forecasting")

        self.model_config = self.yaml_config.get("model", {})
        self.model_type = self.model_config.get("type", "xgboost")
        self.model_params = self.model_config.get("params", {})

        logger.info(f"Model trainer initialized (type: {self.model_type})")

    def load_features(self, filename: str = "train.parquet") -> pd.DataFrame:
        """
        Load features from S3.

        Args:
            filename: Feature file name

        Returns:
            DataFrame with features
        """
        key = f"features/{filename}"
        logger.info(f"Loading features from {key}")

        df = self.s3_client.download_parquet(key)
        logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")

        return df

    def prepare_data(
        self,
        df: pd.DataFrame,
        target_col: str = "quantity",
        test_size: float = 0.2
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """
        Prepare train/test split.

        Args:
            df: Input DataFrame
            target_col: Target column name
            test_size: Test set proportion

        Returns:
            X_train, X_test, y_train, y_test
        """
        logger.info("Preparing data for training")

        # Define feature columns (exclude identifiers and target)
        exclude_cols = [
            "date", "store_id", "sku", target_col,
            "num_transactions", "total_amount", "event_id"
        ]

        feature_cols = [col for col in df.columns if col not in exclude_cols]

        # Handle categorical features
        categorical_cols = ["day_of_week", "month", "quarter", "is_weekend", "is_holiday"]
        for col in categorical_cols:
            if col in df.columns:
                df[col] = df[col].astype("category")

        X = df[feature_cols]
        y = df[target_col]

        # Time-based split (more realistic for time series)
        df_sorted = df.sort_values("date")
        split_idx = int(len(df_sorted) * (1 - test_size))

        X_train = df_sorted[feature_cols].iloc[:split_idx]
        X_test = df_sorted[feature_cols].iloc[split_idx:]
        y_train = df_sorted[target_col].iloc[:split_idx]
        y_test = df_sorted[target_col].iloc[split_idx:]

        logger.info(
            f"Train size: {len(X_train)}, Test size: {len(X_test)}, "
            f"Features: {len(feature_cols)}"
        )

        return X_train, X_test, y_train, y_test

    def train_model(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        model_type: Optional[str] = None,
        params: Optional[Dict] = None
    ):
        """
        Train the model.

        Args:
            X_train: Training features
            y_train: Training target
            model_type: Model type override
            params: Model parameters override

        Returns:
            Trained model
        """
        model_type = model_type or self.model_type
        params = params or self.model_params

        logger.info(f"Training {model_type} model with params: {params}")

        if model_type == "xgboost":
            model = xgb.XGBRegressor(**params)
        elif model_type == "random_forest":
            model = RandomForestRegressor(**params)
        else:
            raise ValueError(f"Unknown model type: {model_type}")

        model.fit(X_train, y_train)

        logger.info("Model training complete")

        return model

    def evaluate_model(
        self,
        model,
        X_test: pd.DataFrame,
        y_test: pd.Series
    ) -> Dict[str, float]:
        """
        Evaluate model performance.

        Args:
            model: Trained model
            X_test: Test features
            y_test: Test target

        Returns:
            Dictionary with metrics
        """
        logger.info("Evaluating model")

        y_pred = model.predict(X_test)

        metrics = {
            "mae": mean_absolute_error(y_test, y_pred),
            "rmse": np.sqrt(mean_squared_error(y_test, y_pred)),
            "r2": r2_score(y_test, y_pred)
        }

        logger.info(f"Metrics: MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}, "
                   f"R2={metrics['r2']:.4f}")

        return metrics

    def train_and_log(
        self,
        feature_file: str = "train.parquet",
        run_name: Optional[str] = None
    ) -> str:
        """
        Complete training pipeline with MLflow logging.

        Args:
            feature_file: Feature file name
            run_name: MLflow run name

        Returns:
            Run ID
        """
        logger.info("Starting training pipeline with MLflow tracking")

        # Load features
        df = self.load_features(feature_file)

        # Prepare data
        X_train, X_test, y_train, y_test = self.prepare_data(df)

        # Start MLflow run
        with mlflow.start_run(run_name=run_name) as run:
            run_id = run.info.run_id

            # Log parameters
            mlflow.log_param("model_type", self.model_type)
            mlflow.log_param("train_samples", len(X_train))
            mlflow.log_param("test_samples", len(X_test))
            mlflow.log_param("num_features", len(X_train.columns))

            for param_name, param_value in self.model_params.items():
                mlflow.log_param(param_name, param_value)

            # Train model
            model = self.train_model(X_train, y_train)

            # Evaluate
            metrics = self.evaluate_model(model, X_test, y_test)

            # Log metrics
            for metric_name, metric_value in metrics.items():
                mlflow.log_metric(metric_name, metric_value)

            # Log feature importance
            if hasattr(model, "feature_importances_"):
                feature_importance = pd.DataFrame({
                    "feature": X_train.columns,
                    "importance": model.feature_importances_
                }).sort_values("importance", ascending=False)

                # Save as artifact
                importance_path = "feature_importance.csv"
                feature_importance.to_csv(importance_path, index=False)
                mlflow.log_artifact(importance_path)
                os.remove(importance_path)

            # Log model
            if self.model_type == "xgboost":
                mlflow.xgboost.log_model(model, "model")
            else:
                mlflow.sklearn.log_model(model, "model")

            # Register model
            model_uri = f"runs:/{run_id}/model"
            model_name = self.config.model_name

            logger.info(f"Registering model: {model_name}")

            model_version = mlflow.register_model(model_uri, model_name)

            logger.info(f"Model registered: {model_name} version {model_version.version}")

            # Log additional info
            mlflow.set_tag("training_date", datetime.utcnow().isoformat())
            mlflow.set_tag("data_source", feature_file)

            logger.info(f"Training complete. Run ID: {run_id}")

            return run_id


def main():
    """CLI entry point for model training."""
    import argparse

    parser = argparse.ArgumentParser(description="Model Training Pipeline")
    parser.add_argument(
        "--feature-file",
        type=str,
        default="train.parquet",
        help="Feature file name"
    )
    parser.add_argument(
        "--run-name",
        type=str,
        default=None,
        help="MLflow run name"
    )

    args = parser.parse_args()

    trainer = ModelTrainer()
    run_id = trainer.train_and_log(
        feature_file=args.feature_file,
        run_name=args.run_name
    )

    print(f"Training complete. Run ID: {run_id}")


if __name__ == "__main__":
    main()
