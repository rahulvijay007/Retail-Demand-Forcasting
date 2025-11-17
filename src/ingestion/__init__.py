"""Data ingestion from Kafka/S3 to aggregated Parquet files."""

from .ingest import DataIngestion

__all__ = ["DataIngestion"]
