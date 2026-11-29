"""Етап 2: очищення всіх текстових колонок та дедублікація."""
import os
import re
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, types as T


def clean_text(text):
    # Function from the preparation material, preserving actual missing values.
    if text is None:
        return None
    return re.sub(r'''[^a-zA-Z0-9,.\"']''', '', str(text))


def main():
    root = Path(os.environ.get("DATA_ROOT", "/opt/airflow/data"))
    spark = SparkSession.builder.appName("BronzeToSilver").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    clean_text_udf = F.udf(clean_text, T.StringType())
    try:
        for table in ("athlete_bio", "athlete_event_results"):
            raw = spark.read.parquet(str(root / "bronze" / table))
            before = raw.count()
            # Apply the UDF to every string column; retain other types unchanged.
            cleaned = raw.select(*[
                clean_text_udf(F.col(field.name)).alias(field.name)
                if isinstance(field.dataType, T.StringType) else F.col(field.name)
                for field in raw.schema.fields
            ]).dropDuplicates().cache()
            try:
                after = cleaned.count()
                output = root / "silver" / table
                cleaned.write.mode("overwrite").parquet(str(output))
                restored = spark.read.parquet(str(output))
                if restored.count() != after:
                    raise ValueError(f"Silver row count changed: {table}")
                if cleaned.exceptAll(restored).limit(1).count() or restored.exceptAll(cleaned).limit(1).count():
                    raise ValueError(f"Silver values changed after Parquet write: {table}")
                print(f"SILVER VERIFIED: table={table}, before={before}, after={after}, duplicates_removed={before-after}", flush=True)
                print(f"SILVER RESULT: {table}", flush=True)
                columns = ["athlete_id", "name", "sex", "height", "weight", "country_noc"] if table == "athlete_bio" else ["athlete_id", "sport", "medal", "country_noc"]
                restored.select(*columns).orderBy("athlete_id").show(10, truncate=22)
            finally:
                cleaned.unpersist()
        print("BRONZE TO SILVER PASSED: both tables verified", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
