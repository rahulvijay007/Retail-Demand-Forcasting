"""Model validation and promotion logic."""

from typing import Dict, Optional

import mlflow
from mlflow.tracking import MlflowClient

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class ModelValidator:
    """Validates and promotes models in MLflow Model Registry."""

    def __init__(self):
        """Initialize model validator."""
        self.config = get_config()
        mlflow.set_tracking_uri(self.config.mlflow_tracking_uri)

        self.client = MlflowClient()
        self.model_name = self.config.model_name

        logger.info("Model validator initialized")

    def get_production_model(self) -> Optional[Dict]:
        """
        Get current production model info.

        Returns:
            Dictionary with model info or None
        """
        try:
            versions = self.client.get_latest_versions(
                self.model_name,
                stages=["Production"]
            )

            if not versions:
                logger.info("No production model found")
                return None

            version = versions[0]

            # Get run metrics
            run = self.client.get_run(version.run_id)
            metrics = run.data.metrics

            return {
                "version": version.version,
                "run_id": version.run_id,
                "metrics": metrics
            }

        except Exception as e:
            logger.warning(f"Error getting production model: {e}")
            return None

    def get_model_version_info(self, version: str) -> Dict:
        """
        Get model version information.

        Args:
            version: Model version number

        Returns:
            Dictionary with model info
        """
        model_version = self.client.get_model_version(self.model_name, version)

        run = self.client.get_run(model_version.run_id)
        metrics = run.data.metrics

        return {
            "version": model_version.version,
            "run_id": model_version.run_id,
            "stage": model_version.current_stage,
            "metrics": metrics
        }

    def compare_models(
        self,
        candidate_run_id: str,
        metric: str = "mae",
        lower_is_better: bool = True
    ) -> bool:
        """
        Compare candidate model with production model.

        Args:
            candidate_run_id: Run ID of candidate model
            metric: Metric to compare
            lower_is_better: Whether lower metric values are better

        Returns:
            True if candidate is better than production
        """
        logger.info(f"Comparing candidate model (run: {candidate_run_id}) with production")

        # Get candidate metrics
        candidate_run = self.client.get_run(candidate_run_id)
        candidate_metric = candidate_run.data.metrics.get(metric)

        if candidate_metric is None:
            logger.error(f"Candidate model has no '{metric}' metric")
            return False

        # Get production model
        production_model = self.get_production_model()

        if production_model is None:
            logger.info("No production model exists, candidate will be promoted")
            return True

        production_metric = production_model["metrics"].get(metric)

        if production_metric is None:
            logger.warning(f"Production model has no '{metric}' metric")
            return True

        # Compare
        if lower_is_better:
            is_better = candidate_metric < production_metric
        else:
            is_better = candidate_metric > production_metric

        logger.info(
            f"Candidate {metric}: {candidate_metric:.4f}, "
            f"Production {metric}: {production_metric:.4f}, "
            f"Candidate is better: {is_better}"
        )

        return is_better

    def promote_model(
        self,
        run_id: str,
        stage: str = "Production",
        archive_existing: bool = True
    ) -> None:
        """
        Promote model to specified stage.

        Args:
            run_id: Run ID of model to promote
            stage: Target stage (Staging or Production)
            archive_existing: Archive existing models in target stage
        """
        logger.info(f"Promoting model from run {run_id} to {stage}")

        # Get model version for this run
        versions = self.client.search_model_versions(f"run_id='{run_id}'")

        if not versions:
            logger.error(f"No model version found for run {run_id}")
            return

        version = versions[0]

        # Archive existing models in target stage
        if archive_existing:
            existing_versions = self.client.get_latest_versions(
                self.model_name,
                stages=[stage]
            )

            for existing_version in existing_versions:
                logger.info(
                    f"Archiving existing {stage} model version {existing_version.version}"
                )
                self.client.transition_model_version_stage(
                    name=self.model_name,
                    version=existing_version.version,
                    stage="Archived"
                )

        # Promote new model
        self.client.transition_model_version_stage(
            name=self.model_name,
            version=version.version,
            stage=stage
        )

        logger.info(f"Model version {version.version} promoted to {stage}")

    def validate_and_promote(
        self,
        run_id: str,
        metric: str = "mae",
        threshold: Optional[float] = None,
        auto_promote: Optional[bool] = None
    ) -> bool:
        """
        Validate candidate model and promote if better.

        Args:
            run_id: Run ID of candidate model
            metric: Metric to use for comparison
            threshold: Optional threshold for promotion
            auto_promote: Whether to auto-promote (defaults to config)

        Returns:
            True if model was promoted
        """
        if auto_promote is None:
            auto_promote = self.config.auto_promote

        logger.info(f"Validating model from run {run_id}")

        # Get candidate metrics
        candidate_run = self.client.get_run(run_id)
        candidate_metric = candidate_run.data.metrics.get(metric)

        if candidate_metric is None:
            logger.error(f"Candidate model has no '{metric}' metric")
            return False

        # Check threshold
        if threshold is not None:
            if candidate_metric > threshold:
                logger.warning(
                    f"Candidate {metric} ({candidate_metric:.4f}) exceeds threshold "
                    f"({threshold:.4f})"
                )
                return False

        # Compare with production
        is_better = self.compare_models(run_id, metric=metric, lower_is_better=True)

        if is_better:
            logger.info("Candidate model is better than production")

            if auto_promote:
                self.promote_model(run_id, stage="Production")
                logger.info("Model automatically promoted to Production")
                return True
            else:
                self.promote_model(run_id, stage="Staging")
                logger.info("Model promoted to Staging (manual promotion required)")
                return False
        else:
            logger.info("Candidate model is not better than production")
            return False


def main():
    """CLI entry point for model validation."""
    import argparse

    parser = argparse.ArgumentParser(description="Model Validation & Promotion")
    parser.add_argument(
        "--run-id",
        type=str,
        required=True,
        help="MLflow run ID to validate"
    )
    parser.add_argument(
        "--metric",
        type=str,
        default="mae",
        help="Metric to use for comparison"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Optional metric threshold"
    )
    parser.add_argument(
        "--auto-promote",
        action="store_true",
        help="Automatically promote to Production if better"
    )

    args = parser.parse_args()

    validator = ModelValidator()
    promoted = validator.validate_and_promote(
        run_id=args.run_id,
        metric=args.metric,
        threshold=args.threshold,
        auto_promote=args.auto_promote
    )

    if promoted:
        print(f"Model promoted to Production")
    else:
        print("Model not promoted")


if __name__ == "__main__":
    main()
