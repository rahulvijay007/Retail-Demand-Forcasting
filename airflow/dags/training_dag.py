"""Training DAG - runs daily to retrain and validate models."""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago


def run_training():
    """Train a new model."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.training.train import ModelTrainer

    trainer = ModelTrainer()
    run_id = trainer.train_and_log(run_name=f"scheduled_training_{datetime.utcnow().isoformat()}")

    # Store run_id for next task
    return run_id


def run_validation(**context):
    """Validate and promote model."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.training.validate import ModelValidator

    # Get run_id from previous task
    ti = context["ti"]
    run_id = ti.xcom_pull(task_ids="train_model")

    validator = ModelValidator()
    promoted = validator.validate_and_promote(run_id, metric="mae", auto_promote=True)

    return promoted


def run_drift_check():
    """Run drift detection."""
    import sys
    sys.path.insert(0, "/opt/airflow")

    from src.monitoring.drift_check import DriftDetector

    detector = DriftDetector()
    report = detector.run_drift_check(days_back=7)

    return report


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

dag = DAG(
    "model_training_pipeline",
    default_args=default_args,
    description="Daily model training, validation, and drift detection",
    schedule_interval="0 2 * * *",  # Daily at 2 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["training", "mlops"],
)

training_task = PythonOperator(
    task_id="train_model",
    python_callable=run_training,
    dag=dag,
)

validation_task = PythonOperator(
    task_id="validate_and_promote",
    python_callable=run_validation,
    provide_context=True,
    dag=dag,
)

drift_task = PythonOperator(
    task_id="check_drift",
    python_callable=run_drift_check,
    dag=dag,
)

# Set dependencies
training_task >> validation_task
drift_task  # Independent task
