"""Етап 3: читання результатів із MySQL та публікація JSON-подій у Kafka."""
import os
import signal
from threading import Event
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = SparkSession.builder.appName("MySQLToKafka").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    url = (
        f"jdbc:mysql://{os.environ['MYSQL_HOST']}:{os.environ['MYSQL_PORT']}/"
        f"{os.environ['MYSQL_DATABASE']}?allowPublicKeyRetrieval=true&useSSL=false"
    )
    # Етап 3: читання результатів змагань із MySQL через JDBC.
    results = spark.read.format("jdbc").options(
        url=url, driver="com.mysql.cj.jdbc.Driver",
        dbtable="athlete_event_results",
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
    ).load().cache()
    try:
        count = results.count()
        print(f"Publishing {count} competition results to Kafka...", flush=True)
        # Preserve all CSV fields in the JSON payload; athlete_id is the Kafka key.
        events = results.select(
            F.col("athlete_id").cast("string").alias("key"),
            F.to_json(F.struct(*[F.col(c) for c in results.columns]),
                      options={"ignoreNullFields": "false"}).alias("value"),
        )
        events.write.format("kafka").option(
            "kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]
        ).option("topic", "athlete_event_results").option("kafka.acks", "all").save()
        print(f"PUBLISHED: {count} rows to athlete_event_results. Do not rerun the producer unless you want another copy of the events.", flush=True)
    finally:
        results.unpersist()
    if os.environ.get("KEEP_SPARK_UI") == "1":
        stopped = Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        signal.signal(signal.SIGINT, lambda *_: stopped.set())
        print("Producer Spark UI: http://localhost:4041. Publishing is finished; UI remains available.", flush=True)
        stopped.wait()
finally:
    spark.stop()
