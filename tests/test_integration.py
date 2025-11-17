"""Integration tests for the complete pipeline."""

import pytest
import pandas as pd
from datetime import datetime, timedelta

from src.simulator.pos_producer import POSProducer
from src.ingestion.ingest import DataIngestion
from src.features.build_features import FeatureBuilder


class TestPipelineIntegration:
    """Integration tests for the ML pipeline."""

    def test_simulator_to_dataframe(self):
        """Test that simulator generates valid data."""
        producer = POSProducer(use_kafka=False, fallback_to_s3=False)

        events = []
        for _ in range(10):
            event = producer._generate_event()
            events.append(event)

        df = pd.DataFrame(events)

        assert len(df) == 10
        assert "event_id" in df.columns
        assert "timestamp" in df.columns
        assert "quantity" in df.columns

    def test_aggregation_pipeline(self, sample_sales_events):
        """Test data aggregation."""
        ingestion = DataIngestion(use_kafka=False)

        df = pd.DataFrame(sample_sales_events)
        agg_df = ingestion.aggregate_daily(df)

        assert len(agg_df) > 0
        assert "date" in agg_df.columns
        assert "quantity" in agg_df.columns
        assert "store_id" in agg_df.columns
        assert "sku" in agg_df.columns

    def test_feature_pipeline(self, sample_aggregated_data):
        """Test feature engineering pipeline."""
        builder = FeatureBuilder()

        df = sample_aggregated_data.copy()
        df["date"] = pd.to_datetime(df["date"])

        # Add time features
        df = builder.create_time_features(df)
        df = builder.create_lag_features(df)
        df = builder.create_rolling_features(df)

        # Check that features were created
        assert "day_of_week" in df.columns
        assert "quantity_lag_1" in df.columns
        assert "quantity_rolling_mean_7d" in df.columns

        # Check no NaN in critical columns after sufficient data
        df_subset = df[df["date"] >= pd.Timestamp("2024-02-01")]
        if len(df_subset) > 0:
            assert df_subset["day_of_week"].notna().all()

    @pytest.mark.slow
    def test_end_to_end_data_flow(self):
        """Test end-to-end data flow from simulator to features."""
        # This is a slower integration test
        # Generate data
        producer = POSProducer(use_kafka=False, fallback_to_s3=False)

        events = []
        base_date = datetime(2024, 1, 1)

        for i in range(500):  # More data for meaningful features
            timestamp = base_date + timedelta(hours=i)
            event = producer._generate_event(timestamp)
            events.append(event)

        # Ingest and aggregate
        ingestion = DataIngestion(use_kafka=False)
        df = pd.DataFrame(events)
        agg_df = ingestion.aggregate_daily(df)

        assert len(agg_df) > 0

        # Build features
        builder = FeatureBuilder()
        agg_df["date"] = pd.to_datetime(agg_df["date"])

        features_df = builder.create_time_features(agg_df)
        features_df = builder.create_lag_features(features_df)
        features_df = builder.create_rolling_features(features_df)

        # Verify feature quality
        assert len(features_df) > 0
        assert features_df["day_of_week"].min() >= 0
        assert features_df["day_of_week"].max() <= 6

        # Check that we have sufficient data for model training
        features_df = features_df.dropna()
        assert len(features_df) > 30  # Enough for training
