"""POS data simulator that generates synthetic sale events."""

import json
import random
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import yaml
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

from ..utils.config import get_config, load_yaml_config
from ..utils.logger import get_logger
from ..utils.storage import S3StorageClient

logger = get_logger(__name__)


class POSProducer:
    """Generates and publishes synthetic POS sale events."""

    def __init__(
        self,
        config_path: str = "config.yaml",
        use_kafka: bool = True,
        fallback_to_s3: bool = True
    ):
        """
        Initialize POS producer.

        Args:
            config_path: Path to configuration YAML
            use_kafka: Whether to try using Kafka
            fallback_to_s3: Fall back to S3 if Kafka unavailable
        """
        self.app_config = get_config()
        self.yaml_config = load_yaml_config(config_path)

        self.stores = self.yaml_config.get("stores", [])
        self.skus = self.yaml_config.get("skus", [])

        if not self.stores or not self.skus:
            logger.warning("No stores or SKUs in config, using defaults")
            self._generate_default_config()

        self.kafka_producer: Optional[KafkaProducer] = None
        self.s3_client: Optional[S3StorageClient] = None
        self.use_s3_fallback = False

        if use_kafka:
            self._init_kafka()

        if fallback_to_s3 and (not self.kafka_producer or self.use_s3_fallback):
            self._init_s3()

        logger.info(
            f"POS Producer initialized with {len(self.stores)} stores, "
            f"{len(self.skus)} SKUs"
        )

    def _generate_default_config(self) -> None:
        """Generate default stores and SKUs if config is missing."""
        self.stores = [
            {"store_id": f"STORE_{i:03d}", "location": f"City{i}", "size": "medium"}
            for i in range(1, 11)
        ]
        self.skus = [
            {
                "sku_id": f"SKU_{i:03d}",
                "category": random.choice(["Electronics", "Clothing", "Food", "Home"]),
                "base_price": round(random.uniform(10, 500), 2),
                "seasonality": random.choice(["none", "seasonal", "holiday"])
            }
            for i in range(1, 51)
        ]

    def _init_kafka(self) -> None:
        """Initialize Kafka producer."""
        try:
            self.kafka_producer = KafkaProducer(
                bootstrap_servers=self.app_config.kafka_bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                acks="all",
                retries=3,
                max_in_flight_requests_per_connection=1
            )
            logger.info(
                f"Kafka producer connected to {self.app_config.kafka_bootstrap_servers}"
            )
        except (NoBrokersAvailable, Exception) as e:
            logger.warning(f"Kafka not available: {e}. Will use S3 fallback.")
            self.kafka_producer = None
            self.use_s3_fallback = True

    def _init_s3(self) -> None:
        """Initialize S3 storage client."""
        try:
            self.s3_client = S3StorageClient()
            logger.info("S3 client initialized for fallback storage")
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            raise

    def _generate_event(self, timestamp: Optional[datetime] = None) -> Dict:
        """
        Generate a single synthetic sale event.

        Args:
            timestamp: Event timestamp (defaults to now)

        Returns:
            Sale event dictionary
        """
        if timestamp is None:
            timestamp = datetime.utcnow()

        store = random.choice(self.stores)
        sku = random.choice(self.skus)

        # Add some randomness and seasonality
        base_price = sku["base_price"]
        price_variation = random.uniform(0.9, 1.1)
        price = round(base_price * price_variation, 2)

        # Quantity depends on price and category
        if base_price < 50:
            quantity = random.randint(1, 10)
        elif base_price < 200:
            quantity = random.randint(1, 5)
        else:
            quantity = random.randint(1, 3)

        # Weekend boost
        if timestamp.weekday() >= 5:
            quantity = int(quantity * random.uniform(1.2, 1.5))

        # Holiday season boost (Nov-Dec)
        if timestamp.month in [11, 12] and sku.get("seasonality") == "holiday":
            quantity = int(quantity * random.uniform(1.5, 2.0))

        event = {
            "event_id": str(uuid.uuid4()),
            "timestamp": timestamp.isoformat() + "Z",
            "store_id": store["store_id"],
            "sku": sku["sku_id"],
            "category": sku.get("category", "Unknown"),
            "quantity": quantity,
            "price": price,
            "total_amount": round(quantity * price, 2)
        }

        return event

    def publish_event(self, event: Dict) -> None:
        """
        Publish event to Kafka or S3.

        Args:
            event: Sale event dictionary
        """
        if self.kafka_producer:
            try:
                future = self.kafka_producer.send(
                    self.app_config.kafka_topic,
                    value=event
                )
                future.get(timeout=10)
                logger.debug(f"Published event to Kafka: {event['event_id']}")
                return
            except Exception as e:
                logger.error(f"Failed to publish to Kafka: {e}")
                if not self.s3_client:
                    raise

        if self.s3_client:
            try:
                # Save to S3 under raw/pos/YYYY-MM-DD/UUID.json
                timestamp = datetime.fromisoformat(event["timestamp"].replace("Z", ""))
                date_str = timestamp.strftime("%Y-%m-%d")
                key = f"raw/pos/{date_str}/{event['event_id']}.json"

                self.s3_client.upload_json(event, key)
                logger.debug(f"Saved event to S3: {key}")
            except Exception as e:
                logger.error(f"Failed to save to S3: {e}")
                raise

    def run(
        self,
        duration_seconds: Optional[int] = None,
        events_per_second: Optional[float] = None
    ) -> None:
        """
        Run the POS producer continuously.

        Args:
            duration_seconds: How long to run (None = infinite)
            events_per_second: Event generation rate
        """
        if events_per_second is None:
            events_per_second = self.app_config.simulator_rate

        sleep_time = 1.0 / events_per_second if events_per_second > 0 else 1.0

        logger.info(
            f"Starting POS producer (rate: {events_per_second} events/sec, "
            f"duration: {duration_seconds or 'infinite'})"
        )

        start_time = time.time()
        event_count = 0

        try:
            while True:
                event = self._generate_event()
                self.publish_event(event)
                event_count += 1

                if event_count % 100 == 0:
                    logger.info(f"Published {event_count} events")

                if duration_seconds and (time.time() - start_time) >= duration_seconds:
                    break

                time.sleep(sleep_time + random.uniform(-0.1, 0.1))

        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
        finally:
            if self.kafka_producer:
                self.kafka_producer.flush()
                self.kafka_producer.close()

            logger.info(f"POS producer stopped. Total events: {event_count}")

    def generate_historical_data(
        self,
        start_date: datetime,
        end_date: datetime,
        events_per_day: int = 1000
    ) -> None:
        """
        Generate historical data for backtesting.

        Args:
            start_date: Start date for historical data
            end_date: End date for historical data
            events_per_day: Number of events to generate per day
        """
        logger.info(
            f"Generating historical data from {start_date.date()} to {end_date.date()}"
        )

        current_date = start_date
        total_events = 0

        while current_date <= end_date:
            for _ in range(events_per_day):
                # Distribute events throughout the day
                hour = random.randint(8, 22)  # Business hours
                minute = random.randint(0, 59)
                second = random.randint(0, 59)

                timestamp = current_date.replace(
                    hour=hour, minute=minute, second=second
                )

                event = self._generate_event(timestamp)
                self.publish_event(event)
                total_events += 1

            logger.info(f"Generated {events_per_day} events for {current_date.date()}")
            current_date += timedelta(days=1)

        logger.info(f"Historical data generation complete. Total events: {total_events}")


def main():
    """CLI entry point for POS producer."""
    import argparse

    parser = argparse.ArgumentParser(description="POS Data Simulator")
    parser.add_argument(
        "--mode",
        choices=["stream", "historical"],
        default="stream",
        help="Run mode: stream or historical"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Duration in seconds (for stream mode)"
    )
    parser.add_argument(
        "--rate",
        type=float,
        default=None,
        help="Events per second (for stream mode)"
    )
    parser.add_argument(
        "--start-date",
        type=str,
        default=None,
        help="Start date for historical mode (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end-date",
        type=str,
        default=None,
        help="End date for historical mode (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--events-per-day",
        type=int,
        default=1000,
        help="Events per day (for historical mode)"
    )

    args = parser.parse_args()

    producer = POSProducer()

    if args.mode == "stream":
        producer.run(duration_seconds=args.duration, events_per_second=args.rate)
    else:
        start_date = datetime.fromisoformat(args.start_date) if args.start_date else (
            datetime.utcnow() - timedelta(days=90)
        )
        end_date = datetime.fromisoformat(args.end_date) if args.end_date else (
            datetime.utcnow()
        )

        producer.generate_historical_data(
            start_date, end_date, events_per_day=args.events_per_day
        )


if __name__ == "__main__":
    main()
