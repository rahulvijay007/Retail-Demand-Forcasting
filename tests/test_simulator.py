"""Tests for POS simulator."""

import pytest
from datetime import datetime

from src.simulator.pos_producer import POSProducer
from src.simulator.weather_fetcher import WeatherFetcher


class TestPOSProducer:
    """Test POS producer."""

    def test_init(self):
        """Test initialization."""
        producer = POSProducer(use_kafka=False, fallback_to_s3=False)
        assert producer is not None
        assert len(producer.stores) > 0
        assert len(producer.skus) > 0

    def test_generate_event(self):
        """Test event generation."""
        producer = POSProducer(use_kafka=False, fallback_to_s3=False)
        event = producer._generate_event()

        assert "event_id" in event
        assert "timestamp" in event
        assert "store_id" in event
        assert "sku" in event
        assert "quantity" in event
        assert "price" in event
        assert "total_amount" in event

        assert event["quantity"] > 0
        assert event["price"] > 0
        assert event["total_amount"] == event["quantity"] * event["price"]

    def test_generate_event_with_timestamp(self):
        """Test event generation with specific timestamp."""
        producer = POSProducer(use_kafka=False, fallback_to_s3=False)
        timestamp = datetime(2024, 12, 25, 10, 0, 0)  # Christmas
        event = producer._generate_event(timestamp)

        assert timestamp.isoformat() in event["timestamp"]


class TestWeatherFetcher:
    """Test weather fetcher."""

    def test_init(self):
        """Test initialization."""
        fetcher = WeatherFetcher()
        assert fetcher is not None
        assert fetcher.use_mock is True

    def test_generate_mock_weather(self):
        """Test mock weather generation."""
        fetcher = WeatherFetcher()
        date = datetime(2024, 7, 15)  # Summer
        weather = fetcher._generate_mock_weather(date, "New York")

        assert "date" in weather
        assert "location" in weather
        assert "temperature" in weather
        assert "precipitation" in weather
        assert "humidity" in weather
        assert "condition" in weather

        # Summer temperature should be warm
        assert weather["temperature"] > 15

    def test_generate_mock_holidays(self):
        """Test mock holiday generation."""
        fetcher = WeatherFetcher()
        holidays = fetcher._generate_mock_holidays(2024)

        assert len(holidays) > 0
        assert any(h["name"] == "Christmas Day" for h in holidays)
        assert any(h["name"] == "Independence Day" for h in holidays)
