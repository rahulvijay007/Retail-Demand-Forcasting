"""Pytest configuration and fixtures."""

import os
import sys
from datetime import datetime, timedelta

import pandas as pd
import pytest

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def sample_sales_events():
    """Generate sample sale events."""
    events = []
    base_date = datetime(2024, 1, 1)

    for i in range(100):
        event = {
            "event_id": f"event_{i}",
            "timestamp": (base_date + timedelta(hours=i)).isoformat() + "Z",
            "store_id": f"STORE_{(i % 5) + 1:03d}",
            "sku": f"SKU_{(i % 10) + 1:03d}",
            "category": "Electronics",
            "quantity": i % 10 + 1,
            "price": 99.99,
            "total_amount": (i % 10 + 1) * 99.99
        }
        events.append(event)

    return events


@pytest.fixture
def sample_aggregated_data():
    """Generate sample aggregated data."""
    dates = pd.date_range(start='2024-01-01', end='2024-03-01', freq='D')

    data = []
    for date in dates:
        for store_id in [f"STORE_{i:03d}" for i in range(1, 6)]:
            for sku in [f"SKU_{i:03d}" for i in range(1, 11)]:
                data.append({
                    "date": date.date(),
                    "store_id": store_id,
                    "sku": sku,
                    "quantity": 10 + (hash(f"{date}{store_id}{sku}") % 20),
                    "total_amount": 999.99,
                    "price": 99.99,
                    "num_transactions": 5
                })

    return pd.DataFrame(data)


@pytest.fixture
def sample_features():
    """Generate sample feature data."""
    df = pd.DataFrame({
        "date": pd.date_range(start='2024-01-15', end='2024-03-01', freq='D'),
        "store_id": "STORE_001",
        "sku": "SKU_001",
        "quantity": range(1, 47),
        "price": 99.99,
        "day_of_week": [i % 7 for i in range(46)],
        "month": 1,
        "is_weekend": [int(i % 7 >= 5) for i in range(46)],
        "is_holiday": 0,
        "temperature": 15.0,
        "precipitation": 0.0,
        "humidity": 65,
        "quantity_lag_1": range(0, 46),
        "quantity_lag_7": range(-6, 40),
        "quantity_rolling_mean_7d": range(1, 47),
        "quantity_rolling_std_7d": 2.0,
    })

    return df
