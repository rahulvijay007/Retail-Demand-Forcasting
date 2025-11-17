"""Daily ingestion DAG - runs hourly to aggregate sales data."""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago


def run_ingestion():
    """Run data ingestion from Kafka or S3."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.ingestion.ingest import DataIngestion

    ingestion = DataIngestion()
    try:
        ingestion.run_ingestion(mode="auto")
    finally:
        ingestion.close()


def run_feature_build():
    """Run feature building."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.features.build_features import FeatureBuilder

    builder = FeatureBuilder()
    builder.run()


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

dag = DAG(
    "daily_ingestion_pipeline",
    default_args=default_args,
    description="Daily data ingestion and feature building",
    schedule_interval="@hourly",
    start_date=days_ago(1),
    catchup=False,
    tags=["ingestion", "features"],
)

ingestion_task = PythonOperator(
    task_id="ingest_data",
    python_callable=run_ingestion,
    dag=dag,
)

feature_task = PythonOperator(
    task_id="build_features",
    python_callable=run_feature_build,
    dag=dag,
)

# Set dependencies
ingestion_task >> feature_task
