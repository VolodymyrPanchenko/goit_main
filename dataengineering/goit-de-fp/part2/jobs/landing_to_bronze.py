"""Етап 1: завантаження оригінальних CSV та збереження bronze у Parquet."""
import csv
import hashlib
import os
from pathlib import Path
import requests
from pyspark.sql import SparkSession

COLUMNS = {
    "athlete_bio": ["athlete_id", "name", "sex", "born", "height", "weight", "country", "country_noc", "description", "special_notes"],
    "athlete_event_results": ["edition", "edition_id", "country_noc", "sport", "event", "result_id", "athlete", "athlete_id", "pos", "medal", "isTeamSport"],
}


def download_csv(table, landing):
    url = f"https://ftp.goit.study/neoversity/{table}.csv"
    destination = landing / f"{table}.csv"
    temporary = destination.with_suffix(".csv.part")
    digest = hashlib.sha256()
    print(f"DOWNLOADING: {url}", flush=True)
    try:
        with requests.get(url, stream=True, timeout=(15, 180)) as response:
            response.raise_for_status()
            with temporary.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        output.write(chunk)
                        digest.update(chunk)
        # Validate CSV structure before replacing an existing downloaded original.
        with temporary.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source, strict=True)
            header = next(reader)
            if header != COLUMNS[table]:
                raise ValueError(f"Unexpected CSV header for {table}: {header}")
            count = 0
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f"{table}: invalid field count at record {count + 1}")
                count += 1
        if count == 0:
            raise ValueError(f"Empty input: {table}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"DOWNLOAD OK: table={table}, csv_rows={count}, sha256={digest.hexdigest()}", flush=True)
    return destination, count


def main():
    root = Path(os.environ.get("DATA_ROOT", "/opt/airflow/data"))
    landing = root / "landing"
    landing.mkdir(parents=True, exist_ok=True)
    spark = SparkSession.builder.appName("LandingToBronze").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try:
        for table in COLUMNS:
            source, csv_count = download_csv(table, landing)
            # Keep raw fields as strings. Numeric conversion belongs to the gold job.
            df = spark.read.options(
                header=True, inferSchema=False, multiLine=True, quote='"', escape='"',
                mode="FAILFAST", encoding="UTF-8", enforceSchema=False,
            ).csv(str(source)).cache()
            try:
                spark_count = df.count()
                if df.columns != COLUMNS[table] or spark_count != csv_count:
                    raise ValueError(f"CSV/Spark mismatch: {table}, csv={csv_count}, spark={spark_count}")
                output = root / "bronze" / table
                df.write.mode("overwrite").parquet(str(output))
                restored = spark.read.parquet(str(output))
                parquet_count = restored.count()
                if parquet_count != csv_count or restored.columns != df.columns:
                    raise ValueError(f"Parquet round-trip mismatch: {table}")
                if df.exceptAll(restored).limit(1).count() or restored.exceptAll(df).limit(1).count():
                    raise ValueError(f"Parquet values changed: {table}")
                print(f"BRONZE VERIFIED: table={table}, csv={csv_count}, spark={spark_count}, parquet={parquet_count}, values_equal=True", flush=True)
                # Final DataFrame preview for the Airflow task log and submission screenshot.
                print(f"BRONZE RESULT: {table}", flush=True)
                if table == "athlete_bio":
                    restored.select("athlete_id", "name", "sex", "height", "weight", "country_noc").show(10, truncate=22)
                else:
                    restored.select("athlete_id", "sport", "medal", "country_noc").show(10, truncate=22)
            finally:
                df.unpersist()
        print("LANDING TO BRONZE PASSED: both tables verified", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
