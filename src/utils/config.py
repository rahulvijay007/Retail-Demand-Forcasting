"""Configuration management using environment variables and YAML."""

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """Application configuration from environment variables."""

    # General
    local: bool = Field(default=True, alias="LOCAL")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # MinIO / S3
    minio_root_user: str = Field(default="minioadmin", alias="MINIO_ROOT_USER")
    minio_root_password: str = Field(default="minioadmin", alias="MINIO_ROOT_PASSWORD")
    minio_endpoint: str = Field(default="minio:9000", alias="MINIO_ENDPOINT")
    minio_bucket: str = Field(default="retail-demand", alias="MINIO_BUCKET")
    minio_use_ssl: bool = Field(default=False, alias="MINIO_USE_SSL")
    aws_access_key_id: str = Field(default="minioadmin", alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = Field(default="minioadmin", alias="AWS_SECRET_ACCESS_KEY")

    # Kafka
    kafka_bootstrap_servers: str = Field(default="kafka:9092", alias="KAFKA_BOOTSTRAP_SERVERS")
    kafka_topic: str = Field(default="pos-sales", alias="KAFKA_TOPIC")
    kafka_group_id: str = Field(default="pos-consumer-group", alias="KAFKA_GROUP_ID")

    # MLflow
    mlflow_tracking_uri: str = Field(default="http://mlflow:5000", alias="MLFLOW_TRACKING_URI")
    mlflow_backend_store_uri: str = Field(
        default="postgresql://mlflow:mlflow@postgres:5432/mlflow",
        alias="MLFLOW_BACKEND_STORE_URI"
    )
    mlflow_artifact_root: str = Field(
        default="s3://retail-demand/mlflow-artifacts",
        alias="MLFLOW_ARTIFACT_ROOT"
    )
    model_name: str = Field(default="RetailDemand", alias="MODEL_NAME")
    model_uri: str = Field(default="models:/RetailDemand/Production", alias="MODEL_URI")

    # Database
    postgres_user: str = Field(default="mlflow", alias="POSTGRES_USER")
    postgres_password: str = Field(default="mlflow", alias="POSTGRES_PASSWORD")
    postgres_db: str = Field(default="mlflow", alias="POSTGRES_DB")

    # Simulator
    simulator_rate: float = Field(default=1.0, alias="SIMULATOR_RATE")
    num_stores: int = Field(default=10, alias="NUM_STORES")
    num_skus: int = Field(default=50, alias="NUM_SKUS")

    # Training
    train_test_split: float = Field(default=0.8, alias="TRAIN_TEST_SPLIT")
    random_state: int = Field(default=42, alias="RANDOM_STATE")
    auto_promote: bool = Field(default=True, alias="AUTO_PROMOTE")
    metric_threshold: float = Field(default=0.9, alias="METRIC_THRESHOLD")

    # Serving
    model_server_host: str = Field(default="0.0.0.0", alias="MODEL_SERVER_HOST")
    model_server_port: int = Field(default=8080, alias="MODEL_SERVER_PORT")

    # Monitoring
    drift_check_interval: int = Field(default=3600, alias="DRIFT_CHECK_INTERVAL")
    drift_threshold: float = Field(default=0.1, alias="DRIFT_THRESHOLD")

    # External APIs (optional)
    openweather_api_key: Optional[str] = Field(default=None, alias="OPENWEATHER_API_KEY")
    holiday_api_key: Optional[str] = Field(default=None, alias="HOLIDAY_API_KEY")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


def load_yaml_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.

    Args:
        config_path: Path to YAML configuration file

    Returns:
        Dictionary with configuration
    """
    path = Path(config_path)
    if not path.exists():
        return {}

    with open(path, "r") as f:
        return yaml.safe_load(f)


_config_instance: Optional[Config] = None


def get_config() -> Config:
    """
    Get singleton configuration instance.

    Returns:
        Configuration instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance
