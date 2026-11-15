import random
import time
from datetime import datetime

from airflow import DAG
from airflow.operators.python import BranchPythonOperator, PythonOperator
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.providers.common.sql.sensors.sql import SqlSensor
from airflow.utils.trigger_rule import TriggerRule


MYSQL_CONN_ID = "goit_mysql_db"
MEDAL_TASK_IDS = ["count_bronze", "count_silver", "count_gold"]


def choose_medal_branch():
    return random.choice(MEDAL_TASK_IDS)


def wait_for_delay(delay_seconds):
    time.sleep(int(delay_seconds))


with DAG(
    dag_id="olympic_medal_counts",
    description="Randomly count one Olympic medal type, store it, wait, then check freshness",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    render_template_as_native_obj=True,
    tags=["goit", "mysql", "branching", "sensor"],
) as dag:
    create_medal_counts_table = SQLExecuteQueryOperator(
        task_id="create_medal_counts_table",
        conn_id=MYSQL_CONN_ID,
        sql="""
            CREATE TABLE IF NOT EXISTS medal_counts (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                medal_type VARCHAR(10) NOT NULL,
                `count` BIGINT NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """,
    )

    choose_medal = BranchPythonOperator(
        task_id="choose_medal",
        python_callable=choose_medal_branch,
    )

    count_bronze = SQLExecuteQueryOperator(
        task_id="count_bronze",
        conn_id=MYSQL_CONN_ID,
        sql="""
            INSERT INTO medal_counts (medal_type, `count`, created_at)
            SELECT 'Bronze', COUNT(*), CURRENT_TIMESTAMP
            FROM athlete_event_results
            WHERE TRIM(medal) = 'Bronze'
        """,
    )

    count_silver = SQLExecuteQueryOperator(
        task_id="count_silver",
        conn_id=MYSQL_CONN_ID,
        sql="""
            INSERT INTO medal_counts (medal_type, `count`, created_at)
            SELECT 'Silver', COUNT(*), CURRENT_TIMESTAMP
            FROM athlete_event_results
            WHERE TRIM(medal) = 'Silver'
        """,
    )

    count_gold = SQLExecuteQueryOperator(
        task_id="count_gold",
        conn_id=MYSQL_CONN_ID,
        sql="""
            INSERT INTO medal_counts (medal_type, `count`, created_at)
            SELECT 'Gold', COUNT(*), CURRENT_TIMESTAMP
            FROM athlete_event_results
            WHERE TRIM(medal) = 'Gold'
        """,
    )

    delay = PythonOperator(
        task_id="delay",
        python_callable=wait_for_delay,
        op_kwargs={"delay_seconds": "{{ dag_run.conf.get('delay_seconds', 5) if dag_run else 5 }}"},
        trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS,
    )

    check_latest_record_freshness = SqlSensor(
        task_id="check_latest_record_freshness",
        conn_id=MYSQL_CONN_ID,
        sql="""
            SELECT CASE
                WHEN MAX(created_at) IS NOT NULL
                 AND MAX(created_at) >= CURRENT_TIMESTAMP - INTERVAL 30 SECOND
                THEN 1
                ELSE 0
            END
            FROM medal_counts
        """,
        poke_interval=5,
        timeout=30,
        mode="poke",
    )

    create_medal_counts_table >> choose_medal >> [count_bronze, count_silver, count_gold]
    [count_bronze, count_silver, count_gold] >> delay >> check_latest_record_freshness
