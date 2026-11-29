FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && ln -s "$(dirname $(dirname $(readlink -f $(which java))))" /opt/java \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/opt/java
USER airflow
RUN pip install --no-cache-dir \
    "apache-airflow==2.10.5" \
    "apache-airflow-providers-apache-spark==4.11.3" \
    "pyspark==3.5.7" \
    && pip check
