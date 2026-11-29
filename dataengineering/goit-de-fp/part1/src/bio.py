"""Read and clean athlete biographies for the streaming join."""
import os
from pyspark.sql import functions as F


def read_clean_bio(spark):
    # Етап 1: читання athlete_bio з MySQL через JDBC.
    url = (
        f"jdbc:mysql://{os.environ['MYSQL_HOST']}:{os.environ['MYSQL_PORT']}/"
        f"{os.environ['MYSQL_DATABASE']}?allowPublicKeyRetrieval=true&useSSL=false"
    )
    raw = spark.read.format("jdbc").options(
        url=url, driver="com.mysql.cj.jdbc.Driver", dbtable="athlete_bio",
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
    ).load()
    # Етап 2: виключення порожніх та нечислових height і weight.
    # Accept whole numbers and decimals; reject ranges and text rather than guessing.
    numeric = r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$"
    valid = raw.filter(
        F.trim(F.col("height")).rlike(numeric)
        & F.trim(F.col("weight")).rlike(numeric)
    )
    return valid.select(
        F.col("athlete_id").cast("long").alias("athlete_id"),
        "name", "sex", "country_noc",
        F.trim(F.col("height")).cast("double").alias("height"),
        F.trim(F.col("weight")).cast("double").alias("weight"),
    )
