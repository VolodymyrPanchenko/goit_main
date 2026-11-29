"""Read-only checks for Spark, MySQL JDBC, and the Kafka connector."""
import os
import signal
from threading import Event
from pyspark.sql import SparkSession
from bio import read_clean_bio

spark = SparkSession.builder.appName("CheckEnvironment").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    print(f"Spark version: {spark.version}")
    url = (
        f"jdbc:mysql://{os.environ['MYSQL_HOST']}:{os.environ['MYSQL_PORT']}/"
        f"{os.environ['MYSQL_DATABASE']}?allowPublicKeyRetrieval=true&useSSL=false"
    )
    counts = spark.read.format("jdbc").options(
        url=url,
        driver="com.mysql.cj.jdbc.Driver",
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        query="SELECT 'athlete_bio' AS table_name, COUNT(*) AS row_count FROM athlete_bio "
              "UNION ALL SELECT 'athlete_event_results', COUNT(*) FROM athlete_event_results",
    ).load()
    counts.show(truncate=False)
    # Етапи 1–2: читання й очищення біографічних даних.
    bio = read_clean_bio(spark).cache()
    try:
        clean_count = bio.count()
        total_count = next(row.row_count for row in counts.collect() if row.table_name == "athlete_bio")
        print(f"BIO CLEANING: total={total_count}, valid={clean_count}, excluded={total_count - clean_count}", flush=True)
        bio.orderBy("athlete_id").show(20, truncate=False)
        bio.printSchema()
    finally:
        bio.unpersist()
    # Construct the Kafka streaming source without starting a query or consuming events.
    stream = spark.readStream.format("kafka").option(
        "kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]
    ).option("subscribe", "athlete_event_results").load()
    stream.printSchema()
    print("JDBC read and Kafka source initialization: OK. Broker connectivity is checked by Compose healthcheck.")
    if os.environ.get("KEEP_SPARK_UI") == "1":
        stopped = Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        signal.signal(signal.SIGINT, lambda *_: stopped.set())
        print("Spark UI: http://localhost:4040 — waiting until the container is stopped.", flush=True)
        stopped.wait()
finally:
    spark.stop()
