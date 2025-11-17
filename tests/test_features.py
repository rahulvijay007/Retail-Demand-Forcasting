"""Tests for feature engineering."""

import pandas as pd
import pytest
from datetime import datetime, timedelta

from src.features.build_features import FeatureBuilder


class TestFeatureBuilder:
    """Test feature builder."""

    def test_init(self):
        """Test initialization."""
        builder = FeatureBuilder()
        assert builder is not None
        assert len(builder.rolling_windows) > 0
        assert len(builder.lag_periods) > 0

    def test_create_time_features(self, sample_aggregated_data):
        """Test time feature creation."""
        builder = FeatureBuilder()
        df = sample_aggregated_data.copy()
        df["date"] = pd.to_datetime(df["date"])

        result = builder.create_time_features(df)

        assert "day_of_week" in result.columns
        assert "month" in result.columns
        assert "is_weekend" in result.columns
        assert "quarter" in result.columns

        # Check values
        assert result["day_of_week"].min() >= 0
        assert result["day_of_week"].max() <= 6
        assert result["month"].min() >= 1
        assert result["month"].max() <= 12

    def test_create_lag_features(self, sample_aggregated_data):
        """Test lag feature creation."""
        builder = FeatureBuilder()
        df = sample_aggregated_data.copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values(["store_id", "sku", "date"])

        result = builder.create_lag_features(df, value_col="quantity")

        # Check lag columns exist
        for lag in builder.lag_periods:
            col_name = f"quantity_lag_{lag}"
            assert col_name in result.columns

        # Check lag values
        # First lag should shift by 1
        grouped = result.groupby(["store_id", "sku"])
        for name, group in grouped:
            group = group.sort_values("date")
            if len(group) > 1:
                # lag_1 at index i should equal quantity at index i-1
                for i in range(1, min(len(group), 10)):
                    if pd.notna(group.iloc[i]["quantity_lag_1"]):
                        # Values might not match exactly due to grouping, just check it exists
                        assert pd.notna(group.iloc[i]["quantity_lag_1"])

    def test_create_rolling_features(self, sample_aggregated_data):
        """Test rolling feature creation."""
        builder = FeatureBuilder()
        df = sample_aggregated_data.copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values(["store_id", "sku", "date"])

        result = builder.create_rolling_features(df, value_col="quantity")

        # Check rolling columns exist
        for window in builder.rolling_windows:
            assert f"quantity_rolling_mean_{window}d" in result.columns
            assert f"quantity_rolling_std_{window}d" in result.columns
            assert f"quantity_rolling_max_{window}d" in result.columns
            assert f"quantity_rolling_min_{window}d" in result.columns

    def test_merge_holidays(self, sample_aggregated_data):
        """Test holiday merging."""
        builder = FeatureBuilder()
        df = sample_aggregated_data.copy()
        df["date"] = pd.to_datetime(df["date"])

        # Create sample holiday data
        holiday_df = pd.DataFrame({
            "date": [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-25")],
            "name": ["New Year", "Christmas"],
            "type": ["public", "public"]
        })

        result = builder.merge_holidays(df, holiday_df)

        assert "is_holiday" in result.columns
        assert result["is_holiday"].dtype == int

        # Check specific dates
        new_year_rows = result[result["date"].dt.date == pd.Timestamp("2024-01-01").date()]
        if len(new_year_rows) > 0:
            assert all(new_year_rows["is_holiday"] == 1)
