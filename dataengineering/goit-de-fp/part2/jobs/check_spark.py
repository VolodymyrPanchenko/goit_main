"""Check Spark execution and a Parquet round trip inside an Airflow task."""
import os
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("Part2EnvironmentCheck").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
try:
    path = os.path.join(os.environ.get("DATA_ROOT", "/opt/airflow/data"), "checks", "spark_probe")
    df = spark.createDataFrame([(1, "Spark"), (2, "Airflow")], ["id", "tool"])
    df.write.mode("overwrite").parquet(path)
    restored = spark.read.parquet(path)
    assert {(r.id, r.tool) for r in restored.collect()} == {(1, "Spark"), (2, "Airflow")}
    restored.withColumn("timestamp", F.current_timestamp()).orderBy("id").show(truncate=False)
    print(f"SPARK CHECK PASSED: Spark {spark.version}; Parquet write/read verified", flush=True)
finally:
    spark.stop()
