"""Етап 3: об'єднання silver таблиць та агрегування до gold/avg_stats."""
import os
from pathlib import Path
from pyspark.sql import SparkSession, functions as F


def main():
    root = Path(os.environ.get("DATA_ROOT", "/opt/airflow/data"))
    spark = SparkSession.builder.appName("SilverToGold").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    stats = None
    try:
        raw_bio = spark.read.parquet(str(root / "silver" / "athlete_bio"))
        events = spark.read.parquet(str(root / "silver" / "athlete_event_results"))
        # Numeric conversion happens after silver cleanup, without guessing ranges or units.
        numeric = r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$"
        bio = raw_bio.filter(
            F.trim(F.col("height")).rlike(numeric) & F.trim(F.col("weight")).rlike(numeric)
        ).select(
            F.col("athlete_id").alias("bio_athlete_id"), "sex",
            F.col("height").cast("double").alias("height"),
            F.col("weight").cast("double").alias("weight"),
        )
        print(f"GOLD INPUT: biographies={raw_bio.count()}, valid_biographies={bio.count()}, events={events.count()}", flush=True)
        # Both IDs remain strings from the original CSV; join does not truncate identifiers.
        joined = events.alias("e").join(
            bio.alias("b"), F.col("e.athlete_id") == F.col("b.bio_athlete_id"), "inner"
        ).select(
            F.col("e.sport").alias("sport"),
            F.when(F.col("e.medal").isNull() | (F.col("e.medal") == ""), "No medal").otherwise(F.col("e.medal")).alias("medal"),
            F.col("b.sex").alias("sex"),
            # The country represented in this competition, as in part 1.
            F.col("e.country_noc").alias("country_noc"),
            "height", "weight",
        )
        joined_count = joined.count()
        stats = joined.groupBy("sport", "medal", "sex", "country_noc").agg(
            F.avg("height").alias("avg_height"),
            F.avg("weight").alias("avg_weight"),
            F.count("*").alias("event_count"),
        ).withColumn("timestamp", F.current_timestamp()).cache()
        group_count = stats.count()
        if group_count == 0:
            raise ValueError("Gold is empty")
        output = root / "gold" / "avg_stats"
        stats.write.mode("overwrite").parquet(str(output))
        restored = spark.read.parquet(str(output)).cache()
        try:
            saved_groups = restored.count()
            saved_events = restored.agg(F.sum("event_count")).first()[0]
            if saved_groups != group_count or saved_events != joined_count:
                raise ValueError("Gold counts do not match the joined inputs")
            if stats.exceptAll(restored).limit(1).count() or restored.exceptAll(stats).limit(1).count():
                raise ValueError("Gold values changed after Parquet write")
            print(f"GOLD VERIFIED: groups={saved_groups}, joined_events={saved_events}, values_equal=True", flush=True)
            print("GOLD RESULT: gold/avg_stats", flush=True)
            restored.orderBy("sport", "medal", "sex", "country_noc").show(15, truncate=22)
        finally:
            restored.unpersist()
        print("SILVER TO GOLD PASSED", flush=True)
    finally:
        if stats is not None:
            stats.unpersist()
        spark.stop()


if __name__ == "__main__":
    main()
