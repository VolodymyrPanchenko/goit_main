"""Environment check only; the final project DAG is added after local job checks."""
import pendulum
from airflow import DAG
from airflow.providers.apache.spark.operators.spark_submit import SparkSubmitOperator

with DAG(
    dag_id="part2_check_environment",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["part2", "check"],
) as dag:
    check_spark = SparkSubmitOperator(
        task_id="check_spark",
        application="/opt/airflow/jobs/check_spark.py",
        conn_id="spark_default",
        conf={"spark.sql.shuffle.partitions": "2", "spark.sql.session.timeZone": "UTC", "spark.ui.enabled": "false"},
        driver_memory="1g",
        verbose=True,
    )
