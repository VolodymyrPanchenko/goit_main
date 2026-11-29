"""Основний DAG фінального проєкту: послідовний запуск bronze, silver та gold."""
import pendulum
from airflow import DAG
from airflow.providers.apache.spark.operators.spark_submit import SparkSubmitOperator

with DAG(
    dag_id="part2_project_solution",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["part2", "project"],
) as dag:
    landing_to_bronze = SparkSubmitOperator(
        task_id="landing_to_bronze",
        application="/opt/airflow/jobs/landing_to_bronze.py",
        conn_id="spark_default",
        conf={"spark.sql.shuffle.partitions": "2", "spark.sql.session.timeZone": "UTC", "spark.ui.enabled": "false"},
        driver_memory="1g",
        verbose=True,
    )

    bronze_to_silver = SparkSubmitOperator(
        task_id="bronze_to_silver",
        application="/opt/airflow/jobs/bronze_to_silver.py",
        conn_id="spark_default",
        conf={"spark.sql.shuffle.partitions": "2", "spark.sql.session.timeZone": "UTC", "spark.ui.enabled": "false"},
        driver_memory="1g",
        verbose=True,
    )

    silver_to_gold = SparkSubmitOperator(
        task_id="silver_to_gold",
        application="/opt/airflow/jobs/silver_to_gold.py",
        conn_id="spark_default",
        conf={"spark.sql.shuffle.partitions": "2", "spark.sql.session.timeZone": "UTC", "spark.ui.enabled": "false"},
        driver_memory="1g",
        verbose=True,
    )

    landing_to_bronze >> bronze_to_silver >> silver_to_gold
