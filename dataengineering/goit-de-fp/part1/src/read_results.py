"""Print actual output Kafka messages from the latest aggregate snapshot."""
import os
from pyspark.sql import SparkSession, functions as F, types as T

spark = SparkSession.builder.appName("PrintKafkaResults").config("spark.ui.enabled", "false").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
try:
    schema = T.StructType([
        T.StructField(name, T.StringType()) for name in ["sport", "medal", "sex", "country_noc"]
    ] + [
        T.StructField("avg_height", T.DoubleType()),
        T.StructField("avg_weight", T.DoubleType()),
        T.StructField("event_count", T.LongType()),
        T.StructField("timestamp", T.StringType()),
        T.StructField("batch_id", T.LongType()),
    ])
    messages = spark.read.format("kafka").option(
        "kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]
    ).option("subscribe", "athlete_avg_stats").option("startingOffsets", "earliest").option(
        "endingOffsets", "latest"
    ).load()
    results = messages.select(F.from_json(F.col("value").cast("string"), schema).alias("data")).select("data.*").cache()
    try:
        latest = results.agg(F.max("batch_id")).first()[0]
        print(f"ACTUAL KAFKA OUTPUT: topic=athlete_avg_stats, latest batch_id={latest}", flush=True)
        results.filter(F.col("batch_id") == latest).orderBy(
            "sport", "medal", "sex", "country_noc"
        ).show(30, truncate=False)
    finally:
        results.unpersist()
finally:
    spark.stop()
