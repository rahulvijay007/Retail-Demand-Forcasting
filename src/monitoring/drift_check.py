"""Data drift detection using Evidently or statistical methods."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import mlflow
import numpy as np
import pandas as pd

try:
    from evidently import ColumnMapping
    from evidently.report import Report
    from evidently.metric_preset import DataDriftPreset, DataQualityPreset
    EVIDENTLY_AVAILABLE = True
except ImportError:
    EVIDENTLY_AVAILABLE = False

from ..utils.config import get_config
from ..utils.logger import get_logger
from ..utils.storage import S3StorageClient

logger = get_logger(__name__)


class DriftDetector:
    """Detects data drift in features."""

    def __init__(self):
        """Initialize drift detector."""
        self.config = get_config()
        self.s3_client = S3StorageClient()

        mlflow.set_tracking_uri(self.config.mlflow_tracking_uri)

        self.use_evidently = EVIDENTLY_AVAILABLE

        if self.use_evidently:
            logger.info("Using Evidently for drift detection")
        else:
            logger.info("Evidently not available, using statistical drift detection")

    def load_baseline_data(self) -> pd.DataFrame:
        """
        Load baseline (reference) data.

        Returns:
            Baseline DataFrame
        """
        logger.info("Loading baseline data")

        try:
            # Use training data as baseline
            df = self.s3_client.download_parquet("features/train.parquet")
            logger.info(f"Loaded {len(df)} baseline records")
            return df
        except Exception as e:
            logger.error(f"Failed to load baseline data: {e}")
            return pd.DataFrame()

    def load_current_data(
        self,
        days_back: int = 7
    ) -> pd.DataFrame:
        """
        Load recent data for comparison.

        Args:
            days_back: Number of days to look back

        Returns:
            Current DataFrame
        """
        logger.info(f"Loading current data (last {days_back} days)")

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_back)

        # Load aggregated data
        keys = self.s3_client.list_objects(prefix="aggregated/")
        parquet_keys = [k for k in keys if k.endswith(".parquet")]

        dfs = []
        for key in parquet_keys:
            try:
                filename = Path(key).name
                file_date_str = filename.replace(".parquet", "")
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

                if start_date <= file_date <= end_date:
                    df = self.s3_client.download_parquet(key)
                    dfs.append(df)
            except Exception as e:
                logger.warning(f"Failed to load {key}: {e}")

        if not dfs:
            logger.warning("No current data found")
            return pd.DataFrame()

        combined_df = pd.concat(dfs, ignore_index=True)
        logger.info(f"Loaded {len(combined_df)} current records")

        return combined_df

    def detect_drift_statistical(
        self,
        baseline: pd.DataFrame,
        current: pd.DataFrame,
        threshold: float = 0.1
    ) -> Dict:
        """
        Statistical drift detection (KS test or simple statistics).

        Args:
            baseline: Baseline DataFrame
            current: Current DataFrame
            threshold: Drift threshold

        Returns:
            Dictionary with drift report
        """
        logger.info("Running statistical drift detection")

        # Select numerical columns
        numerical_cols = baseline.select_dtypes(include=[np.number]).columns.tolist()

        drift_detected = False
        drifted_features = []
        feature_drifts = {}

        for col in numerical_cols:
            if col not in current.columns:
                continue

            baseline_mean = baseline[col].mean()
            baseline_std = baseline[col].std()

            current_mean = current[col].mean()
            current_std = current[col].std()

            # Simple drift metric: relative change in mean
            if baseline_mean != 0:
                mean_drift = abs(current_mean - baseline_mean) / abs(baseline_mean)
            else:
                mean_drift = 0

            # Check if drift exceeds threshold
            if mean_drift > threshold:
                drift_detected = True
                drifted_features.append(col)

            feature_drifts[col] = {
                "baseline_mean": baseline_mean,
                "current_mean": current_mean,
                "baseline_std": baseline_std,
                "current_std": current_std,
                "mean_drift": mean_drift,
                "drifted": mean_drift > threshold
            }

        report = {
            "method": "statistical",
            "drift_detected": drift_detected,
            "num_features": len(numerical_cols),
            "num_drifted": len(drifted_features),
            "drifted_features": drifted_features,
            "threshold": threshold,
            "feature_drifts": feature_drifts,
            "timestamp": datetime.utcnow().isoformat()
        }

        logger.info(
            f"Drift detection complete: {len(drifted_features)}/{len(numerical_cols)} "
            f"features drifted"
        )

        return report

    def detect_drift_evidently(
        self,
        baseline: pd.DataFrame,
        current: pd.DataFrame
    ) -> Dict:
        """
        Drift detection using Evidently.

        Args:
            baseline: Baseline DataFrame
            current: Current DataFrame

        Returns:
            Dictionary with drift report
        """
        logger.info("Running Evidently drift detection")

        # Create drift report
        report = Report(metrics=[
            DataDriftPreset(),
            DataQualityPreset()
        ])

        report.run(
            reference_data=baseline,
            current_data=current
        )

        # Save report
        report_path = f"drift_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html"
        report.save_html(report_path)

        # Upload to MLflow
        try:
            with mlflow.start_run(run_name="drift_detection"):
                mlflow.log_artifact(report_path)
                mlflow.log_metric("drift_detected", 1)  # Placeholder

            import os
            os.remove(report_path)
        except Exception as e:
            logger.warning(f"Failed to log to MLflow: {e}")

        # Extract results
        report_dict = report.as_dict()

        drift_detected = False
        drifted_features = []

        # Parse Evidently results
        try:
            for metric in report_dict.get("metrics", []):
                if metric.get("metric") == "DataDriftTable":
                    drift_by_column = metric.get("result", {}).get("drift_by_columns", {})

                    for col, drift_info in drift_by_column.items():
                        if drift_info.get("drift_detected", False):
                            drift_detected = True
                            drifted_features.append(col)
        except Exception as e:
            logger.warning(f"Failed to parse Evidently results: {e}")

        result = {
            "method": "evidently",
            "drift_detected": drift_detected,
            "num_drifted": len(drifted_features),
            "drifted_features": drifted_features,
            "timestamp": datetime.utcnow().isoformat(),
            "report_path": report_path
        }

        logger.info(f"Evidently drift detection complete: {len(drifted_features)} features drifted")

        return result

    def run_drift_check(
        self,
        days_back: int = 7,
        threshold: float = None
    ) -> Dict:
        """
        Run drift detection.

        Args:
            days_back: Number of days for current data
            threshold: Drift threshold (for statistical method)

        Returns:
            Drift report dictionary
        """
        if threshold is None:
            threshold = self.config.drift_threshold

        logger.info(f"Running drift check (days_back: {days_back}, threshold: {threshold})")

        baseline = self.load_baseline_data()
        current = self.load_current_data(days_back=days_back)

        if baseline.empty or current.empty:
            logger.warning("Insufficient data for drift detection")
            return {
                "drift_detected": False,
                "error": "Insufficient data"
            }

        # Align columns
        common_cols = list(set(baseline.columns) & set(current.columns))
        baseline = baseline[common_cols]
        current = current[common_cols]

        if self.use_evidently and len(baseline) > 10 and len(current) > 10:
            report = self.detect_drift_evidently(baseline, current)
        else:
            report = self.detect_drift_statistical(baseline, current, threshold)

        # Log to MLflow
        try:
            with mlflow.start_run(run_name="drift_detection"):
                mlflow.log_metric("drift_detected", int(report.get("drift_detected", False)))
                mlflow.log_metric("num_drifted", report.get("num_drifted", 0))
                mlflow.log_param("method", report.get("method", "unknown"))
                mlflow.log_param("threshold", threshold)
        except Exception as e:
            logger.warning(f"Failed to log drift metrics to MLflow: {e}")

        return report


def main():
    """CLI entry point for drift detection."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Data Drift Detection")
    parser.add_argument(
        "--days-back",
        type=int,
        default=7,
        help="Days of current data to compare"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Drift threshold for statistical method"
    )

    args = parser.parse_args()

    detector = DriftDetector()
    report = detector.run_drift_check(
        days_back=args.days_back,
        threshold=args.threshold
    )

    print(json.dumps(report, indent=2, default=str))

    if report.get("drift_detected"):
        print("\n⚠️  DRIFT DETECTED!")
        print(f"Drifted features: {report.get('drifted_features', [])}")
    else:
        print("\n✓ No significant drift detected")


if __name__ == "__main__":
    main()
