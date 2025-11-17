"""Weather and holiday data fetch DAG."""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago


def fetch_weather_and_holidays():
    """Fetch weather and holiday data."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.simulator.weather_fetcher import WeatherFetcher

    fetcher = WeatherFetcher()
    fetcher.run_scheduled_fetch()


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

dag = DAG(
    "weather_data_pipeline",
    default_args=default_args,
    description="Fetch weather and holiday data",
    schedule_interval="0 */6 * * *",  # Every 6 hours
    start_date=days_ago(1),
    catchup=False,
    tags=["data", "weather"],
)

fetch_task = PythonOperator(
    task_id="fetch_weather_holidays",
    python_callable=fetch_weather_and_holidays,
    dag=dag,
)
