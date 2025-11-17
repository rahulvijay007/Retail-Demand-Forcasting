"""Data ingestion service that consumes events and writes Parquet files."""

import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

from ..utils.config import get_config
from ..utils.logger import get_logger
from ..utils.storage import S3StorageClient

logger = get_logger(__name__)


class DataIngestion:
    """Ingests sale events from Kafka or S3 and creates aggregated Parquet files."""

    def __init__(self, use_kafka: bool = True):
        """
        Initialize data ingestion service.

        Args:
            use_kafka: Whether to try using Kafka
        """
        self.config = get_config()
        self.s3_client = S3StorageClient()

        self.kafka_consumer: Optional[KafkaConsumer] = None
        self.use_kafka = use_kafka

        if use_kafka:
            self._init_kafka()

        logger.info("Data ingestion service initialized")

    def _init_kafka(self) -> None:
        """Initialize Kafka consumer."""
        try:
            self.kafka_consumer = KafkaConsumer(
                self.config.kafka_topic,
                bootstrap_servers=self.config.kafka_bootstrap_servers,
                group_id=self.config.kafka_group_id,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset="earliest",
                enable_auto_commit=True,
                max_poll_records=1000
            )
            logger.info(
                f"Kafka consumer connected to {self.config.kafka_bootstrap_servers}"
            )
        except (NoBrokersAvailable, Exception) as e:
            logger.warning(f"Kafka not available: {e}. Will use S3 mode.")
            self.kafka_consumer = None
            self.use_kafka = False

    def ingest_from_kafka(
        self,
        batch_size: int = 1000,
        timeout_ms: int = 10000
    ) -> pd.DataFrame:
        """
        Consume events from Kafka.

        Args:
            batch_size: Maximum events per batch
            timeout_ms: Poll timeout in milliseconds

        Returns:
            DataFrame with consumed events
        """
        if not self.kafka_consumer:
            logger.warning("Kafka consumer not available")
            return pd.DataFrame()

        events = []
        try:
            logger.info(f"Polling Kafka for events (timeout: {timeout_ms}ms)...")

            messages = self.kafka_consumer.poll(
                timeout_ms=timeout_ms,
                max_records=batch_size
            )

            for topic_partition, records in messages.items():
                for record in records:
                    events.append(record.value)

            logger.info(f"Consumed {len(events)} events from Kafka")

            if events:
                return pd.DataFrame(events)
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"Error consuming from Kafka: {e}")
            return pd.DataFrame()

    def ingest_from_s3(self, date: Optional[datetime] = None) -> pd.DataFrame:
        """
        Read raw JSON events from S3 for a specific date.

        Args:
            date: Date to ingest (defaults to yesterday)

        Returns:
            DataFrame with events
        """
        if date is None:
            date = datetime.utcnow() - timedelta(days=1)

        date_str = date.strftime("%Y-%m-%d")
        prefix = f"raw/pos/{date_str}/"

        logger.info(f"Ingesting raw events from S3 for {date_str}")

        try:
            keys = self.s3_client.list_objects(prefix=prefix)

            if not keys:
                logger.warning(f"No events found for {date_str}")
                return pd.DataFrame()

            events = []
            for key in keys:
                if key.endswith(".json"):
                    try:
                        event = self.s3_client.download_json(key)
                        events.append(event)
                    except Exception as e:
                        logger.warning(f"Failed to read {key}: {e}")

            logger.info(f"Loaded {len(events)} events from S3")

            if events:
                return pd.DataFrame(events)
            else:
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"Error ingesting from S3: {e}")
            return pd.DataFrame()

    def save_raw_parquet(self, df: pd.DataFrame, date: datetime) -> None:
        """
        Save raw events as daily Parquet file.

        Args:
            df: DataFrame with events
            date: Date for the data
        """
        if df.empty:
            logger.warning("No data to save")
            return

        date_str = date.strftime("%Y-%m-%d")
        key = f"raw/pos_parquet/{date_str}.parquet"

        # Check if file already exists (idempotency)
        if self.s3_client.object_exists(key):
            logger.info(f"Parquet file already exists: {key}")
            # Optionally append or skip
            existing_df = self.s3_client.download_parquet(key)
            df = pd.concat([existing_df, df], ignore_index=True)
            df = df.drop_duplicates(subset=["event_id"], keep="last")
            logger.info(f"Merged with existing data, total rows: {len(df)}")

        self.s3_client.upload_parquet(df, key)
        logger.info(f"Saved {len(df)} records to {key}")

    def aggregate_daily(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate events by store, SKU, and day.

        Args:
            df: DataFrame with raw events

        Returns:
            Aggregated DataFrame
        """
        if df.empty:
            return df

        # Parse timestamp
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["date"] = df["timestamp"].dt.date

        # Aggregate
        agg_df = df.groupby(["date", "store_id", "sku"]).agg({
            "quantity": "sum",
            "total_amount": "sum",
            "price": "mean",
            "event_id": "count"
        }).reset_index()

        agg_df.rename(columns={"event_id": "num_transactions"}, inplace=True)

        logger.info(f"Aggregated to {len(agg_df)} daily records")

        return agg_df

    def save_aggregated_parquet(self, df: pd.DataFrame, date: datetime) -> None:
        """
        Save aggregated daily data as Parquet.

        Args:
            df: Aggregated DataFrame
            date: Date for the data
        """
        if df.empty:
            logger.warning("No aggregated data to save")
            return

        date_str = date.strftime("%Y-%m-%d")
        key = f"aggregated/{date_str}.parquet"

        # Idempotent: overwrite if exists
        self.s3_client.upload_parquet(df, key)
        logger.info(f"Saved aggregated data to {key}")

    def run_ingestion(
        self,
        mode: str = "auto",
        target_date: Optional[datetime] = None
    ) -> None:
        """
        Run ingestion pipeline.

        Args:
            mode: Ingestion mode ('kafka', 's3', or 'auto')
            target_date: Target date for S3 mode
        """
        logger.info(f"Starting ingestion (mode: {mode})")

        if mode == "auto":
            mode = "kafka" if self.use_kafka and self.kafka_consumer else "s3"

        if mode == "kafka":
            df = self.ingest_from_kafka()
        else:
            df = self.ingest_from_s3(date=target_date)

        if df.empty:
            logger.warning("No data ingested")
            return

        # Determine date from data
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        data_date = df["timestamp"].min().date()

        # Save raw parquet
        self.save_raw_parquet(df, datetime.combine(data_date, datetime.min.time()))

        # Aggregate and save
        agg_df = self.aggregate_daily(df)
        self.save_aggregated_parquet(
            agg_df,
            datetime.combine(data_date, datetime.min.time())
        )

        logger.info("Ingestion complete")

    def backfill_ingestion(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> None:
        """
        Backfill ingestion for a date range.

        Args:
            start_date: Start date
            end_date: End date
        """
        logger.info(f"Backfilling ingestion from {start_date.date()} to {end_date.date()}")

        current_date = start_date

        while current_date <= end_date:
            logger.info(f"Processing {current_date.date()}")

            df = self.ingest_from_s3(date=current_date)

            if not df.empty:
                self.save_raw_parquet(df, current_date)
                agg_df = self.aggregate_daily(df)
                self.save_aggregated_parquet(agg_df, current_date)

            current_date += timedelta(days=1)

        logger.info("Backfill complete")

    def close(self) -> None:
        """Close Kafka consumer if open."""
        if self.kafka_consumer:
            self.kafka_consumer.close()
            logger.info("Kafka consumer closed")


def main():
    """CLI entry point for data ingestion."""
    import argparse

    parser = argparse.ArgumentParser(description="Data Ingestion Service")
    parser.add_argument(
        "--mode",
        choices=["auto", "kafka", "s3", "backfill"],
        default="auto",
        help="Ingestion mode"
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Target date for S3 mode (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--start-date",
        type=str,
        default=None,
        help="Start date for backfill (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end-date",
        type=str,
        default=None,
        help="End date for backfill (YYYY-MM-DD)"
    )

    args = parser.parse_args()

    ingestion = DataIngestion()

    try:
        if args.mode == "backfill":
            start_date = datetime.fromisoformat(args.start_date) if args.start_date else (
                datetime.utcnow() - timedelta(days=90)
            )
            end_date = datetime.fromisoformat(args.end_date) if args.end_date else (
                datetime.utcnow()
            )
            ingestion.backfill_ingestion(start_date, end_date)
        else:
            target_date = datetime.fromisoformat(args.date) if args.date else None
            ingestion.run_ingestion(mode=args.mode, target_date=target_date)
    finally:
        ingestion.close()


if __name__ == "__main__":
    main()
