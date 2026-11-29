"""Stages 1–6: Kafka events, MySQL biographies, cumulative aggregates and dual sinks."""
import os
from pyspark.sql import SparkSession, functions as F, types as T
from bio import read_clean_bio

spark = SparkSession.builder.appName("OlympicStreamingJoin").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
bio = None
query = None
try:
    # Етапи 1–2: читання біографій із MySQL та очищення height/weight.
    bio = read_clean_bio(spark).cache()
    print(f"Clean biographies available for join: {bio.count()}", flush=True)

    # Етап 3: читання Kafka та перетворення JSON на окремі колонки.
    schema = T.StructType([
        T.StructField("edition", T.StringType()),
        T.StructField("edition_id", T.LongType()),
        T.StructField("country_noc", T.StringType()),
        T.StructField("sport", T.StringType()),
        T.StructField("event", T.StringType()),
        T.StructField("result_id", T.LongType()),
        T.StructField("athlete", T.StringType()),
        T.StructField("athlete_id", T.LongType()),
        T.StructField("pos", T.StringType()),
        T.StructField("medal", T.StringType()),
        T.StructField("isTeamSport", T.StringType()),
    ])
    kafka = spark.readStream.format("kafka").option(
        "kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]
    ).option("subscribe", "athlete_event_results").option(
        "startingOffsets", "earliest"
    ).option("maxOffsetsPerTrigger", 50000).load()
    events = kafka.select(
        F.from_json(F.col("value").cast("string"), schema).alias("data")
    ).select("data.*")

    # Етап 4: stream-static inner join за athlete_id.
    # country_noc comes from the competition result: the country represented there.
    enriched = events.alias("e").join(
        F.broadcast(bio).alias("b"), F.col("e.athlete_id") == F.col("b.athlete_id"), "inner"
    ).select(
        F.col("e.athlete_id").alias("athlete_id"),
        F.col("e.athlete").alias("athlete"),
        F.col("e.edition").alias("edition"),
        F.col("e.result_id").alias("result_id"),
        F.col("e.sport").alias("sport"),
        F.col("e.event").alias("event"),
        F.col("e.medal").alias("medal"),
        F.col("e.country_noc").alias("country_noc"),
        F.col("b.sex").alias("sex"),
        F.col("b.height").alias("height"),
        F.col("b.weight").alias("weight"),
    )

    # Етап 5: накопичувальні середні за sport, medal, sex, country_noc.
    normalized = enriched.withColumn(
        "medal", F.when(F.col("medal").isNull() | (F.trim(F.col("medal")) == ""),
                        F.lit("No medal")).otherwise(F.trim(F.col("medal")))
    )
    stats = normalized.groupBy("sport", "medal", "sex", "country_noc").agg(
        F.avg("height").alias("avg_height"),
        F.avg("weight").alias("avg_weight"),
        F.count("*").alias("event_count"),
    )
    jdbc_url = (
        f"jdbc:mysql://{os.environ['MYSQL_HOST']}:{os.environ['MYSQL_PORT']}/"
        f"{os.environ['MYSQL_DATABASE']}?allowPublicKeyRetrieval=true&useSSL=false"
    )

    def write_results(batch_df, batch_id):
        # Each batch stores a full snapshot. event_count counts appearances, not unique athletes.
        snapshot = batch_df.withColumn("timestamp", F.current_timestamp()).withColumn(
            "batch_id", F.lit(batch_id).cast("long")
        ).persist()
        try:
            rows = snapshot.count()
            if rows == 0:
                return
            # Етап 6.а): запис агрегатів у вихідний Kafka-топік.
            snapshot.select(
                F.to_json(F.struct("sport", "medal", "sex", "country_noc")).alias("key"),
                F.to_json(F.struct(*[F.col(c) for c in snapshot.columns])).alias("value"),
            ).write.format("kafka").option(
                "kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]
            ).option("topic", "athlete_avg_stats").option("kafka.acks", "all").save()
            # Етап 6.b): запис того самого знімка в MySQL через JDBC.
            snapshot.coalesce(1).write.format("jdbc").options(
                url=jdbc_url, driver="com.mysql.cj.jdbc.Driver",
                dbtable="athlete_avg_stats", user=os.environ["MYSQL_USER"],
                password=os.environ["MYSQL_PASSWORD"], batchsize="1000",
            ).mode("append").save()
            print(f"SAVED BATCH {batch_id}: {rows} aggregate rows to Kafka athlete_avg_stats and MySQL athlete_avg_stats", flush=True)
            snapshot.orderBy("sport", "medal", "sex", "country_noc").show(20, truncate=False)
        finally:
            snapshot.unpersist()

    # New checkpoint: replay existing source events to build aggregate state from scratch.
    # At-least-once sinks: a retry after partial failure can repeat a snapshot.
    query = stats.writeStream.queryName("athlete_avg_stats").outputMode("complete").foreachBatch(
        write_results
    ).option("checkpointLocation", "/tmp/checkpoints/avg-stats-v1").trigger(
        processingTime="10 seconds"
    ).start()
    print("Streaming aggregation started. Spark UI: http://localhost:4040", flush=True)
    query.awaitTermination()
finally:
    if query is not None:
        query.stop()
    if bio is not None:
        bio.unpersist()
    spark.stop()
